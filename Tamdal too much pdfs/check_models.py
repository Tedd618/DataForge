
import os
from google import genai

# NOTE: This script expects the user to set the API key in the code or env
# Since I can't see the user's key, I will ask them to run this or use a placeholder if I had one.
# But better: I'll hardcode a check using the SDK's pattern if possible without a key? No.
# I will create a script that prompts for key or tries to list models.

print("Please run this script and enter your API key when prompted, or hardcode it temporarily to test.")
key = input("Enter Gemini API Key: ")

client = genai.Client(api_key=key)
try:
    models = client.models.list()
    print("Available models:")
    for m in models:
        print(f" - {m.name}")
except Exception as e:
    print(f"Error: {e}")
