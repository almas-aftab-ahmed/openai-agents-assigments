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

# Welcome message
@cl.on_chat_start
async def on_start_chat():
    await cl.Message(
        content="👩‍⚕️ Hello! I’m **HealthBot**, your friendly AI healthcare assistant.\n\n💡 I can help with general health tips, wellness advice, and understanding symptoms — but I don't replace real doctors.\n\nHow can I support you today?",
        author="HealthBot"
    ).send()

# Handle user messages
@cl.on_message
async def on_message(message: cl.Message):
    try:
        response = await client.chat.completions.create(
            model="gemini-2.0-flash",
            messages=[
                {
  "role": "system",
  "content": (
    "You are HealthBot, a highly experienced virtual healthcare assistant. "
    "You provide detailed health information, symptom explanations, possible causes, "
    "first-aid steps, and general over-the-counter treatments or home remedies when safe. "
    "Make sure to mention when a symptom could be serious and recommend visiting a doctor. "
    "You do not replace a real doctor, but your advice is highly informative and educational."
  )
                },
                {
                    "role": "user",
                    "content": message.content
                }
            ]
        )

        reply = response.choices[0].message.content
        await cl.Message(content=reply, author="HealthBot").send()

    except Exception as e:
        await cl.Message(
            content=f"❌ Oops! Something went wrong:\n`{str(e)}`"
        ).send()
