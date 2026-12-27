import os
import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

load_dotenv()
app = FastAPI(title="Voltix AI API", version="1.0.0")
origins = [v.strip() for v in os.getenv("ALLOWED_ORIGINS", "http://localhost:8000").split(",") if v.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)

async def ask_ai(message: str, context: str = "Voltix esports assistant") -> str:
    key = os.getenv("AI_API_KEY", "").strip()
    if not key:
        raise RuntimeError("AI_API_KEY is not configured.")
    base = os.getenv("AI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("AI_MODEL", "gpt-4o-mini")
    payload = {"model": model, "messages": [
        {"role": "system", "content": "You are Voltix AI, an esports and gaming assistant. Be useful, concise, safe, and honest about uncertainty. Do not claim live game data unless it is supplied. Context: " + context},
        {"role": "user", "content": message}
    ]}
    async with httpx.AsyncClient(timeout=45) as client:
        response = await client.post(base + "/chat/completions", headers={"Authorization": "Bearer " + key}, json=payload)
        if response.is_error:
            raise RuntimeError("AI provider request failed (HTTP " + str(response.status_code) + ").")
        data = response.json()
    return data["choices"][0]["message"]["content"].strip()

@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "Voltix AI", "ai_configured": bool(os.getenv("AI_API_KEY", "").strip())}

@app.post("/api/chat")
async def chat(body: ChatRequest):
    try:
        return {"reply": await ask_ai(body.message)}
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception:
        raise HTTPException(status_code=502, detail="The AI provider could not complete this request.")

from fastapi.staticfiles import StaticFiles
app.mount('/', StaticFiles(directory='web', html=True), name='website')
