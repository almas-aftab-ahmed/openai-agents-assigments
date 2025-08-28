import os
import chainlit as cl
import requests
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables
load_dotenv()
weather_api_key = os.getenv("WEATHER_API_KEY")
gemini_api_key = os.getenv("GEMINI_API_KEY")

if not weather_api_key:
    raise ValueError("❌ WEATHER_API_KEY missing in .env file")
if not gemini_api_key:
    raise ValueError("❌ GEMINI_API_KEY missing in .env file")

# Gemini client
client = OpenAI(api_key=gemini_api_key, base_url="https://generativelanguage.googleapis.com/v1beta/openai/")

# Weather function (tool)
def get_weather(city: str) -> str:
    """Fetch current weather for a city using WeatherAPI"""
    url = f"http://api.weatherapi.com/v1/current.json?key={weather_api_key}&q={city}&aqi=no"
    resp = requests.get(url)

    if resp.status_code != 200:
        return f"⚠️ Couldn't fetch weather for {city}"

    try:
        data = resp.json()
        loc = data["location"]["name"]
        country = data["location"]["country"]
        temp = data["current"]["temp_c"]
        cond = data["current"]["condition"]["text"]

        return f"🌍 Weather in {loc}, {country}: {temp}°C, {cond}"
    except Exception as e:
        return f"⚠️ Error parsing data: {str(e)}"


# Register tool with Gemini
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Fetch current weather for a city",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "Name of the city"}
                },
                "required": ["city"],
            },
        },
    }
]


@cl.on_message
async def main(message: cl.Message):
    user_input = message.content

    # Ask Gemini with tool support
    response = client.chat.completions.create(
        model="gemini-2.0-flash",
        messages=[
            {"role": "system", "content": "You are a helpful weather assistant. If user asks about weather, call the tool get_weather."},
            {"role": "user", "content": user_input},
        ],
        tools=tools
    )

    msg = response.choices[0].message

    # If Gemini decides to call tool
    if msg.tool_calls:
        for tool_call in msg.tool_calls:
            if tool_call.function.name == "get_weather":
                args = tool_call.function.arguments
                city = args.get("city", "")
                weather_result = get_weather(city)

                # Send final answer back to user
                await cl.Message(content=weather_result).send()
                return

    # Normal AI text response
    await cl.Message(content=msg.content).send()
