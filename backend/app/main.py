from fastapi import FastAPI

from app.settings import load_settings

settings = load_settings()  # First, so a wrong setting stops the app here with a clear message.

app = FastAPI(title="HR Assistant API")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
