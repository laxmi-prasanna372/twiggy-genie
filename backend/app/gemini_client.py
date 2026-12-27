
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types


load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise ValueError(
        "GEMINI_API_KEY is missing. "
        "Please check your backend/.env file."
    )


# Gemini request timeout: 60 seconds
HTTP_OPTIONS = types.HttpOptions(
    timeout=60000
)


client = genai.Client(
    api_key=GEMINI_API_KEY,
    http_options=HTTP_OPTIONS
)


def get_gemini_client():
    return client
