
import os

from dotenv import load_dotenv
from google import genai

# Load environment variables from .env
load_dotenv()

# Read Gemini API key
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise ValueError(
        "GEMINI_API_KEY is missing. Please check your backend/.env file."
    )

# Create Gemini client
client = genai.Client(api_key=GEMINI_API_KEY)


def get_gemini_client():
    return client

if __name__ == "__main__":
    client = get_gemini_client()

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents="Hello! Introduce yourself as Twiggy Genie, an AI food ordering assistant."
    )

    print(response.text)
