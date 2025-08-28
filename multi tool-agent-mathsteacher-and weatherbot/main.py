import os
import json
import chainlit as cl
from openai import OpenAI
from dotenv import load_dotenv
from tools import add, get_weather, tools

# Load API key
load_dotenv()
gemini_api_key = os.getenv("GEMINI_API_KEY")

if not gemini_api_key:
    raise ValueError("❌ GEMINI_API_KEY missing in .env file")

# Gemini client
client = OpenAI(
    api_key=gemini_api_key,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
)

# 🔹 Welcome Message
@cl.on_chat_start
async def start():
    await cl.Message(
        content="👋 Hey! I'm **Multi-Agent Bot**.\n\n"
                "I can help you with:\n"
                "🧮 Math calculations\n"
                "🌦️ Weather updates\n\n"
                "Just ask me something!"
    ).send()

# 🔹 Handle User Messages
@cl.on_message
async def main(message: cl.Message):
    user_input = message.content

    # Call Gemini with tool support
    response = client.chat.completions.create(
        model="gemini-2.0-flash",
        messages=[
            {"role": "system", "content": "You are a helpful assistant. Use add() for math, get_weather() for weather queries."},
            {"role": "user", "content": user_input},
        ],
        tools=tools
    )

    msg = response.choices[0].message

    # 🔹 If Gemini decides to call a tool
    if msg.tool_calls:
        for tool_call in msg.tool_calls:
            tool_name = tool_call.function.name
            args_str = tool_call.function.arguments

            # Fix: parse string arguments into dict
            try:
                args = json.loads(args_str)
            except:
                args = {}

            if tool_name == "add":
                a = int(args.get("a", 0))
                b = int(args.get("b", 0))
                result = add(a, b)

            elif tool_name == "get_weather":
                city = args.get("city", "")
                result = get_weather(city)

            else:
                result = "⚠️ Unknown tool requested."

            await cl.Message(content=result).send()
            return

    # 🔹 Normal AI text response
    if msg.content:
        await cl.Message(content=msg.content).send()
    else:
        await cl.Message(content="⚠️ No response from AI").send()
