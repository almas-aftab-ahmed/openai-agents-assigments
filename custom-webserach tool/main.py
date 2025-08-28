import os
import httpx
import chainlit as cl
import google.generativeai as genai
from dotenv import load_dotenv
import asyncio

# Load environment variables
load_dotenv()

# Gemini API key
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# Tavily API key
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

# ---------------------------
# Welcome / Intro Message
# ---------------------------
@cl.on_chat_start
async def on_start():
    await cl.Message(
        content=(
            "👋 Hello! I am your **AI Assistant**.\n\n"
            "- Type `search <your query>` to search the web 🌐\n"
            "- Or just ask me anything and I'll answer using Gemini 🤖"
        )
    ).send()

# ---------------------------
# Tavily Web Search Tool
# ---------------------------
async def tavily_search(query: str):
    url = "https://api.tavily.com/search"
    headers = {"Authorization": f"Bearer {TAVILY_API_KEY}"}
    payload = {"query": query, "num_results": 3}

    async with httpx.AsyncClient() as client:
        resp = await client.post(url, headers=headers, json=payload)
        data = resp.json()

    results = []
    for item in data.get("results", []):
        results.append(f"- {item.get('title')}: {item.get('url')}")

    if not results:
        return "No results found."

    return "\n".join(results)

# ---------------------------
# Agent Response
# ---------------------------
async def agent_response(message: str):
    if "search" in message.lower():
        return await tavily_search(message.replace("search", "").strip())

    model = genai.GenerativeModel("gemini-1.5-flash")
    loop = asyncio.get_event_loop()
    resp = await loop.run_in_executor(None, lambda: model.generate_content(message))
    return resp.text

# ---------------------------
# Chainlit Chat App
# ---------------------------
@cl.on_message
async def on_message(message: cl.Message):
    user_input = message.content
    response = await agent_response(user_input)
    await cl.Message(content=response).send()
