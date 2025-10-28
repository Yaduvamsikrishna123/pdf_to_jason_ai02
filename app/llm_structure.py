import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "meta-llama/llama-3.1-8b-instruct:free"  # ✅ free tier model


def structure_with_llm(json_data):
    """Send extracted text to the LLM for summarization."""
    try:
        text = " ".join([p["content"] for p in json_data["pages"]])
        payload = {
            "model": MODEL,
            "messages": [
                {"role": "system", "content": "You are an AI that summarizes textbook chapters."},
                {"role": "user", "content": f"Summarize this chapter briefly:\n{text[:4000]}"},
            ],
        }
        headers = {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
        }
        response = requests.post(OPENROUTER_URL, headers=headers, json=payload)
        data = response.json()
        return data.get("choices", [{}])[0].get("message", {}).get("content", "Summary unavailable.")
    except Exception as e:
        return f"Error during summarization: {e}"


def generate_unique_questions(json_data):
    """Generate questions from JSON text using the LLM."""
    try:
        text = " ".join([p["content"] for p in json_data["pages"]])
        payload = {
            "model": MODEL,
            "messages": [
                {"role": "system", "content": "You are a teacher creating quiz questions."},
                {"role": "user", "content": f"Create 5 unique questions from this text:\n{text[:4000]}"},
            ],
        }
        headers = {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
        }
        response = requests.post(OPENROUTER_URL, headers=headers, json=payload)
        data = response.json()
        return data.get("choices", [{}])[0].get("message", {}).get("content", "Questions unavailable.")
    except Exception as e:
        return f"Error during question generation: {e}"
