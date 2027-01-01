import os

# Set before the app is imported, and stronger than .env, so no test can use the real key.
os.environ["OPENAI_API_KEY"] = "not-a-real-key"
