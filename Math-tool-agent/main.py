import os
import chainlit as cl
from dotenv import load_dotenv
from openai import AsyncOpenAI

# Load environment variables from .env
load_dotenv()
gemini_api_key = os.getenv("GEMINI_API_KEY")

# Safety check
if not gemini_api_key:
    raise ValueError("GEMINI_API_KEY environment variable is not set.")

# Configure OpenAI-compatible client for Gemini
client = AsyncOpenAI(
    api_key=gemini_api_key,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
)

# ---------------- Tool Definition ----------------
def add(a: int, b: int) -> int:
    """Simple addition tool"""
    return a + b

def multiply(a: int, b: int) -> int:
    """Simple multiplication tool"""
    return a * b
# -------------------------------------------------

@cl.on_chat_start
async def on_start_chat():
    await cl.Message(
        content="👋 Hello! I’m **MathBot**.\n\n"
                "💡 I can solve math problems using tools like addition and multiplication.\n"
                "➡️ Example: 'What is 5 + 7?' or 'Multiply 3 and 6'.",
        author="MathBot"
    ).send()

@cl.on_message
async def on_message(message: cl.Message):
    user_text = message.content.lower()

    try:
        # 🔹 Simple logic to detect math queries
        if "+" in user_text:
            parts = user_text.replace("?", "").split("+")
            a, b = int(parts[0].split()[-1]), int(parts[1].split()[0])
            result = add(a, b)
            reply = f"The result of {a} + {b} is **{result}**."
        elif "multiply" in user_text or "x" in user_text:
            nums = [int(s) for s in user_text.split() if s.isdigit()]
            if len(nums) >= 2:
                result = multiply(nums[0], nums[1])
                reply = f"The result of {nums[0]} × {nums[1]} is **{result}**."
            else:
                reply = "Please provide two numbers to multiply."
        else:
            # Otherwise, forward to LLM (Gemini)
            response = await client.chat.completions.create(
                model="gemini-2.0-flash",
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are MathBot, an assistant that solves math problems "
                            "using predefined Python functions (add, multiply). "
                            "If the question is not math-related, give a short friendly response."
                        )
                    },
                    {"role": "user", "content": message.content}
                ]
            )
            reply = response.choices[0].message.content

        await cl.Message(content=reply, author="MathBot").send()

    except Exception as e:
        await cl.Message(
            content=f"❌ Oops! Something went wrong:\n`{str(e)}`"
        ).send()
