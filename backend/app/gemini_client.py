
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types


load_dotenv()

def get_gemini_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Gemini is not configured. Set GEMINI_API_KEY in the backend environment.")
    return genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=60000))
