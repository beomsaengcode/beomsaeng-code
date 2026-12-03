"""B. lc_rag 챗봇에 주소 붙이기: POST /ask {"q": "..."} → {"answer": "..."}"""

import os
from pathlib import Path

from fastapi import FastAPI
from pydantic import BaseModel

os.environ.setdefault("OLLAMA_HOST", "http://host.docker.internal:11434")
from lc_rag import build  # noqa: E402

app, ask = FastAPI(), build(Path(__file__).with_name("policy.md").read_text(encoding="utf-8"))


class Q(BaseModel):
    q: str


@app.post("/ask")
def answer(body: Q):
    return {"answer": ask(body.q)}
