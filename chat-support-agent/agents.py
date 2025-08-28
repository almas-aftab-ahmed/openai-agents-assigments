import inspect
import asyncio

# ---------------------------
# Tool decorator
# ---------------------------
def tool(is_enabled=lambda query: True, error_function=lambda *a, **k: {"status": "error", "message": "Tool failed"}):
    def decorator(func):
        func._is_tool = True
        func._is_enabled = is_enabled
        func._error_function = error_function
        return func
    return decorator

# ---------------------------
# Guardrail decorator
# ---------------------------
def guardrail(func):
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)
    wrapper._is_guardrail = True
    return wrapper

# ---------------------------
# Agent class
# ---------------------------
class Agent:
    def __init__(self, name, instructions, model, client, tools=None, tool_choice="auto", metadata=None):
        self.name = name
        self.instructions = instructions
        self.model = model
        self.client = client
        self.tools = tools or []
        self.tool_choice = tool_choice
        self.metadata = metadata or {}

    async def respond(self, message):
        print(f"[Agent:{self.name}] Responding to: {message}")
        response = await asyncio.to_thread(
            lambda: self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.instructions},
                    {"role": "user", "content": message}
                ]
            )
        )
        # ✅ Fixed: ChatCompletionMessage is not subscriptable
        return response.choices[0].message.content

# ---------------------------
# Runner class (Agent Orchestrator)
# ---------------------------
class Runner:
    def __init__(self, agents):
        self.agents = agents

    async def run(self, messages, start_agent):
        user_msg = messages[-1]["content"]
        print("[Runner] Received message:", user_msg)

        # ---------------------------
        # Step 1: Try tools if enabled
        # ---------------------------
        for tool_func in start_agent.tools:
            if tool_func._is_enabled(user_msg):
                try:
                    order_id = "".join(filter(str.isdigit, user_msg))
                    print(f"[Runner] Tool triggered: {tool_func.__name__} with order_id={order_id}")
                    # Support both sync and async tools
                    if asyncio.iscoroutinefunction(tool_func):
                        result = await tool_func(order_id)
                    else:
                        result = await asyncio.to_thread(lambda: tool_func(order_id))
                    yield type("Event", (), {"type": "tool_call", "tool": tool_func.__name__})
                    yield type("Event", (), {"type": "message", "message": {"content": result["message"]}})
                    return
                except Exception as e:
                    err = tool_func._error_function(user_msg)
                    yield type("Event", (), {"type": "error", "error": err["message"]})
                    return

        # ---------------------------
        # Step 2: Escalate to human if needed
        # ---------------------------
        if "human" in user_msg.lower() or "agent" in user_msg.lower():
            yield type("Event", (), {"type": "handoff"})
            human_agent = [a for a in self.agents if a.name == "HumanAgent"][0]
            resp = await human_agent.respond(user_msg)
            yield type("Event", (), {"type": "message", "message": {"content": resp}})
            return

        # ---------------------------
        # Step 3: Normal LLM reply
        # ---------------------------
        reply = await start_agent.respond(user_msg)
        yield type("Event", (), {"type": "message", "message": {"content": reply}})
