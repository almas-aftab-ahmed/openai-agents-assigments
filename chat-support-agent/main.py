import os
import chainlit as cl
from openai import OpenAI
from agents import Agent, Runner, tool, guardrail
from dotenv import load_dotenv
import asyncio

# ---------------------------
# Load environment variables
# ---------------------------
load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url=os.getenv("OPENAI_BASE_URL")  # Gemini endpoint
)

# ---------------------------
# Simulated Order Database
# ---------------------------
orders_db = {
    "1001": "Shipped ✅ - Tracking ID: 123456",
    "1002": "Processing 🕒 - Expected delivery: 2 days",
    "1003": "Delivered 🎉 - Successfully received",
}

# ---------------------------
# Guardrail: Block Negative / Offensive Input
# ---------------------------
@guardrail
def block_negative_input(message: str):
    bad_words = ["bad", "angry", "stupid", "hate", "idiot"]
    if any(word in message.lower() for word in bad_words):
        return {
            "status": "blocked",
            "message": "⚠️ Please keep the conversation respectful. Your message was blocked."
        }
    return {"status": "ok"}

# ---------------------------
# Function Tool: Order Status Lookup
# ---------------------------
@tool(
    is_enabled=lambda query: "order" in query.lower(),
    error_function=lambda order_id: {
        "status": "error",
        "message": f"❌ No order found with ID {order_id}. Please check your order ID."
    }
)
async def get_order_status(order_id: str):
    """Fetch order status from a simulated database."""
    await asyncio.sleep(0.1)  # simulate async delay
    if order_id in orders_db:
        return {"status": "success", "message": orders_db[order_id]}
    else:
        return {"status": "error", "message": f"No order found with ID {order_id}"}

# ---------------------------
# Bot Agent (AI)
# ---------------------------
BotAgent = Agent(
    name="BotAgent",
    instructions="You are a smart customer support bot. Handle FAQs and order lookups politely. "
                 "If query is too complex, escalate to a human.",
    model="gemini-1.5-flash",
    client=client,
    tools=[get_order_status],
    tool_choice="auto",
    metadata={"department": "customer-support"}
)

# ---------------------------
# Human Agent (Escalation)
# ---------------------------
HumanAgent = Agent(
    name="HumanAgent",
    instructions="You are a human customer support agent. Handle escalated or complex queries empathetically.",
    model="gemini-1.5-pro",
    client=client
)

# ---------------------------
# Runner (Agent Orchestrator)
# ---------------------------
runner = Runner(agents=[BotAgent, HumanAgent])

# ---------------------------
# Chainlit UI
# ---------------------------
@cl.on_chat_start
async def start_chat():
    await cl.Message(
        content=(
            "👋 Hello! I'm your **Assignment 6 Customer Support Bot**.\n\n"
            "I can help you with:\n"
            "- ✅ Answer basic FAQs\n"
            "- 📦 Check your order status (e.g., `Check order 1001`)\n"
            "- 👨‍💻 Escalate to a human agent if needed\n"
        )
    ).send()

@cl.on_message
async def handle_message(message: cl.Message):
    # ---------------------------
    # 1. Run Guardrail check
    # ---------------------------
    guard_result = block_negative_input(message.content)
    if guard_result["status"] == "blocked":
        await cl.Message(content=guard_result["message"]).send()
        return

    # ---------------------------
    # 2. Pass message to Runner (Agents + Tools)
    # ---------------------------
    async for event in runner.run(
        messages=[{"role": "user", "content": message.content}],
        start_agent=BotAgent
    ):
        if event.type == "message":
            await cl.Message(content=event.message["content"]).send()
        elif event.type == "handoff":
            await cl.Message(content="🔀 Escalating to a human agent...").send()
        elif event.type == "tool_call":
            await cl.Message(content=f"🛠️ Tool invoked: {event.tool}").send()
        elif event.type == "error":
            await cl.Message(content=f"⚠️ Error: {event.error}").send()
