import time
import json
import os
import httpx
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

from config import GENAI_BASE_URL, GENAI_API_KEY, GENAI_MODEL, MAX_TOKENS, VECTOR_STORE_PATH, CHAT_HISTORY_PATH
from guardrails import check_input, check_output, redact_pii
from token_optimizer import build_optimized_prompt, count_tokens
from telemetry import log_event, read_telemetry
from vector_store import VectorStore

os.makedirs("data", exist_ok=True)

app = FastAPI(title="GenAI Microservice")
templates = Jinja2Templates(directory="templates")
vector_store = VectorStore(VECTOR_STORE_PATH)

GENAI_API_URL = f"{GENAI_BASE_URL}/chat/completions"

SYSTEM_PROMPT = (
    "You are a helpful, concise AI assistant. "
    "Answer the user's question accurately using the provided context if relevant."
)

# Shared headers — Authorization: Bearer, same as working sample
def _headers() -> dict:
    return {
        "Authorization": f"Bearer {GENAI_API_KEY}",
        "Content-Type": "application/json",
    }


def load_chat_history() -> list[dict]:
    if os.path.exists(CHAT_HISTORY_PATH):
        with open(CHAT_HISTORY_PATH, "r") as f:
            return json.load(f)
    return []


def save_chat_history(history: list[dict]):
    with open(CHAT_HISTORY_PATH, "w") as f:
        json.dump(history[-100:], f, indent=2)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    history = load_chat_history()
    return templates.TemplateResponse("index.html", {"request": request, "history": history})


@app.post("/chat", response_class=HTMLResponse)
async def chat(request: Request, user_input: str = Form(...)):
    history = load_chat_history()
    start_time = time.time()

    # --- Guardrail: Input ---
    is_safe, reason = check_input(user_input)
    if not is_safe:
        latency = (time.time() - start_time) * 1000
        log_event("chat", 0, 0, latency, GENAI_MODEL, "blocked", guardrail_triggered=True)
        history.append({"role": "user", "content": user_input, "blocked": True, "reason": reason})
        save_chat_history(history)
        return templates.TemplateResponse("index.html", {"request": request, "history": history, "error": reason})

    # --- RAG: Retrieve relevant context ---
    context_chunks = vector_store.search(user_input, top_k=3)

    # --- Token Optimization: Build prompt within budget ---
    messages, prompt_token_count = build_optimized_prompt(
        user_query=user_input,
        context_chunks=context_chunks,
        system_prompt=SYSTEM_PROMPT,
        max_total_tokens=3000,
    )

    payload = {
        "model": GENAI_MODEL,
        "messages": messages,
        "max_tokens": MAX_TOKENS,
        "temperature": 0.7,
    }

    ai_response = ""
    completion_tokens = 0
    status = "success"
    error_msg = None

    try:
        async with httpx.AsyncClient(timeout=60.0, verify=False) as client:
            resp = await client.post(GENAI_API_URL, json=payload, headers=_headers())
            if resp.status_code != 200:
                raise Exception(f"HTTP {resp.status_code}: {resp.text}")
            data = resp.json()
            ai_response = data["choices"][0]["message"]["content"]
            usage = data.get("usage", {})
            prompt_token_count = usage.get("prompt_tokens", prompt_token_count)
            completion_tokens = usage.get("completion_tokens", count_tokens(ai_response))
    except Exception as e:
        status = "error"
        error_msg = str(e)
        ai_response = f"Error: {error_msg}"

    # --- Guardrail: Output ---
    out_safe, _ = check_output(ai_response)
    guardrail_hit = False
    if not out_safe:
        ai_response = "[Response filtered by content policy]"
        guardrail_hit = True
        status = "filtered"

    latency = (time.time() - start_time) * 1000

    # --- Telemetry ---
    log_event(
        event_type="chat",
        prompt_tokens=prompt_token_count,
        completion_tokens=completion_tokens,
        latency_ms=latency,
        model=GENAI_MODEL,
        status=status,
        guardrail_triggered=guardrail_hit,
        error=error_msg,
    )

    # --- Store Q&A in vector store for future RAG ---
    if status == "success":
        vector_store.add(
            f"Q: {redact_pii(user_input)}\nA: {redact_pii(ai_response)}",
            meta={"type": "qa"},
        )

    history.append({"role": "user", "content": user_input, "blocked": False})
    history.append({
        "role": "assistant",
        "content": ai_response,
        "tokens": prompt_token_count + completion_tokens,
        "latency_ms": round(latency, 1),
        "rag_used": len(context_chunks) > 0,
    })
    save_chat_history(history)

    return templates.TemplateResponse("index.html", {"request": request, "history": history})


@app.get("/telemetry", response_class=JSONResponse)
async def telemetry():
    return read_telemetry(limit=50)


@app.delete("/history")
async def clear_history():
    save_chat_history([])
    return {"status": "cleared"}


@app.get("/test")
async def test():
    async with httpx.AsyncClient(timeout=10.0, verify=False) as client:
        resp = await client.get("https://jsonplaceholder.typicode.com/posts/1")
        return resp.json()
