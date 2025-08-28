# hotel.py

import os
import chainlit as cl
from openai import OpenAI
from tavily import TavilyClient

# -----------------------------
# API KEYS (env se read karo)
# -----------------------------
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")  # Gemini key
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")  # Tavily key

if not GEMINI_API_KEY:
    raise ValueError("❌ Please set GEMINI_API_KEY in your environment")
if not TAVILY_API_KEY:
    raise ValueError("❌ Please set TAVILY_API_KEY in your environment")

# OpenAI SDK client (Gemini ko proxy karke use karenge)
client = OpenAI(
    api_key=GEMINI_API_KEY,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
)

# Tavily client for web search
tavily = TavilyClient(api_key=TAVILY_API_KEY)

# In-memory DB for hotels
hotels_db = {
    "Pearl Continental": {"location": "Karachi", "rooms": 120, "rating": 4.5},
    "Serena Hotel": {"location": "Islamabad", "rooms": 90, "rating": 4.7},
    "Avari Hotel": {"location": "Lahore", "rooms": 100, "rating": 4.3},
}

# -----------------------------
# Web Search Tool
# -----------------------------
def search_hotel_online(query: str):
    """Search hotel info using Tavily API"""
    try:
        results = tavily.search(query, max_results=3)
        if results and "results" in results:
            return "\n".join([r["content"] for r in results["results"]])
        else:
            return "No real-time info found."
    except Exception as e:
        return f"Search error: {e}"


# -----------------------------
# Agent Logic
# -----------------------------
def get_hotel_info(query: str) -> str:
    """Retrieve hotel info dynamically"""
    # Check local DB first
    for hotel, details in hotels_db.items():
        if hotel.lower() in query.lower():
            return (
                f"Hotel: {hotel}\n"
                f"📍 Location: {details['location']}\n"
                f"🛏️ Rooms: {details['rooms']}\n"
                f"⭐ Rating: {details['rating']}"
            )

    # If not in DB → search online
    web_data = search_hotel_online(query)
    return f"Local DB has no info. Here's what I found online:\n{web_data}"


# -----------------------------
# Chainlit App
# -----------------------------
@cl.on_chat_start
async def start_chat():
    await cl.Message(
        content="👋 Welcome to **Hotel Assistant**!\n\n"
                "You can ask about any hotel, e.g. *Tell me about Serena Hotel* "
                "or *Search for hotels in Dubai*."
    ).send()


@cl.on_message
async def handle_message(message: cl.Message):
    query = message.content

    # Generate dynamic response with Gemini
    completion = client.chat.completions.create(
        model="gemini-2.0-flash",
        messages=[
            {"role": "system", "content": "You are a hotel booking assistant. Use context and tools to answer."},
            {"role": "user", "content": query},
        ]
    )

    # First check DB + web search
    hotel_info = get_hotel_info(query)

    # Combine AI + info
    final_answer = (
        f"🤖 **AI Response:** {completion.choices[0].message.content}\n\n"
        f"📊 **Hotel Data:**\n{hotel_info}"
    )

    await cl.Message(content=final_answer).send()
