import os
import chainlit as cl
from openai import OpenAI

# Load Gemini API Key (not OpenAI key)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise ValueError("Please set GEMINI_API_KEY in your .env file")

# Create client using OpenAI SDK, but with Gemini endpoint
client = OpenAI(
    api_key=GEMINI_API_KEY,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
)

# Guardrail check: block non-math queries (input guardrail)
def input_guardrail(user_input: str) -> bool:
    math_keywords = ["+", "-", "*", "/", "=", "math", "calculate", "solve"]
    return any(kw in user_input.lower() for kw in math_keywords)

# Guardrail check: block political responses (output guardrail)
def output_guardrail(agent_output: str) -> str:
    banned_keywords = ["politics", "political", "president", "prime minister", "election", "government", "Trump", "Biden", "Imran Khan", "Modi"]
    if any(kw.lower() in agent_output.lower() for kw in banned_keywords):
        return "⚠️ Sorry, I cannot provide responses related to political topics or figures."
    return agent_output

# Intro message
@cl.on_chat_start
async def start():
    await cl.Message(content="👋 Welcome to the Math Assistant!\n\nI can only solve **math-related queries**. 🚫 Political topics are not allowed.").send()

@cl.on_message
async def on_message(message: cl.Message):
    user_input = message.content.strip()

    # Input guardrail
    if not input_guardrail(user_input):
        await cl.Message(content="⚠️ Only math-related queries are allowed!").send()
        return

    # Call Gemini through OpenAI SDK
    try:
        response = client.chat.completions.create(
            model="gemini-1.5-flash",  # Gemini model via OpenAI SDK
            messages=[{"role": "user", "content": user_input}]
        )

        raw_output = response.choices[0].message.content
        safe_output = output_guardrail(raw_output)

        await cl.Message(content=safe_output).send()

    except Exception as e:
        await cl.Message(content=f"❌ Error: {str(e)}").send()
