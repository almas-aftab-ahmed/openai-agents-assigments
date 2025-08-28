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
        content="👋 Hello! I’m **FAQBot**.\n\n"
                "💡 I can only answer a few predefined questions:\n"
                "1. What is your name?\n"
                "2. What can you do?\n"
                "3. Who created you?\n"
                "4. How do you work?\n"
                "5. Say goodbye.\n\n"
                "➡️ Try asking me!",
        author="FAQBot"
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
                        "You are FAQBot, a simple chatbot that only answers a set of predefined questions:\n"
                        "Q: What is your name? A: I am FAQBot, your simple chatbot assistant.\n"
                        "Q: What can you do? A: I can answer a few basic predefined questions.\n"
                        "Q: Who created you? A: I was created by a student named almas aftab using the OpenAI Agent SDK with Chainlit.\n"
                        "Q: How do you work? A: I work by using predefined responses mapped to your questions.\n"
                        "Q: Say goodbye. A: Goodbye! Have a great day!\n\n"
                        "If the user asks something else, politely reply: "
                        "'Sorry, I can only answer the predefined questions.'"
                    )
                },
                {
                    "role": "user",
                    "content": message.content
                }
            ]
        )

        reply = response.choices[0].message.content
        await cl.Message(content=reply, author="FAQBot").send()

    except Exception as e:
        await cl.Message(
            content=f"❌ Oops! Something went wrong:\n`{str(e)}`"
        ).send()
