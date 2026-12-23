"""MCP 클라이언트: MCP 서버들을 켜고, 도구 목록을 받아 Ollama 모델에 넘기고, 모델이 고른 도구를 서버에 대신 부른다.

이 파일에는 도구 이름이 하나도 없다. 서버가 tools/list로 알려 준 것만 쓴다.
"""

import json
import os
import sys
import time
from contextlib import AsyncExitStack

import requests
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import get_default_environment, stdio_client

HERE = os.path.dirname(os.path.abspath(__file__))
OLLAMA = "http://localhost:11434/api/chat"
SYSTEM = "너는 회사 업무 도우미다. 오늘은 2026-12-22 화요일이다. 필요하면 도구를 쓰고, 한국어로 짧게 답한다."
MAX_STEPS = 8


def chat(body: dict) -> dict:
    """Ollama 한 번 부르기. 답에 message가 없으면 두 번 더 해 보고, 그래도 없으면 오류를 답으로 돌려준다."""
    last = ""
    for _ in range(3):
        try:
            data = requests.post(OLLAMA, json=body, timeout=300).json()
        except (requests.RequestException, ValueError) as e:
            last = repr(e)
            time.sleep(5)
            continue
        if "message" in data:
            return data["message"]
        last = str(data.get("error", data))[:200]
        time.sleep(5)
    return {"role": "assistant", "content": f"(Ollama 오류: {last})"}


class Hub:
    """서버 여러 개를 한꺼번에 붙인다. 도구 이름 → 그 도구가 있는 서버."""

    def __init__(self, servers: list[dict]):
        self.servers = servers
        self.owner: dict[str, ClientSession] = {}
        self.tools: list[dict] = []
        self.stack = AsyncExitStack()

    async def __aenter__(self):
        for s in self.servers:
            env = {**get_default_environment(), **s.get("env", {})}
            params = StdioServerParameters(command=sys.executable, args=[s["path"]], env=env, cwd=HERE)
            read, write = await self.stack.enter_async_context(stdio_client(params))
            session = await self.stack.enter_async_context(ClientSession(read, write))
            await session.initialize()
            for t in (await session.list_tools()).tools:
                self.owner[t.name] = session
                self.tools.append({"type": "function", "function": {
                    "name": t.name, "description": t.description or "", "parameters": t.input_schema}})
        return self

    async def __aexit__(self, *exc):
        await self.stack.aclose()

    async def call(self, name: str, args: dict) -> str:
        if name not in self.owner:
            return f"error: no tool {name}"
        res = await self.owner[name].call_tool(name, args)
        return "\n".join(c.text for c in res.content if getattr(c, "text", None))


async def ask(hub: Hub, model: str, prompt: str) -> dict:
    msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]
    calls, t0 = [], time.time()
    for _ in range(MAX_STEPS):
        body = {"model": model, "messages": msgs, "tools": hub.tools, "stream": False,
                "options": {"temperature": 0, "seed": 7}}
        if model.startswith("gemma4"):
            body["think"] = False
        msg = chat(body)
        msgs.append(msg)
        if not msg.get("tool_calls"):
            return {"answer": msg.get("content", ""), "calls": calls, "sec": round(time.time() - t0, 1)}
        for tc in msg["tool_calls"]:
            name, args = tc["function"]["name"], tc["function"].get("arguments") or {}
            out = await hub.call(name, args)
            calls.append({"tool": name, "args": args, "result": out})
            msgs.append({"role": "tool", "tool_name": name, "content": out})
    return {"answer": "(걸음 한도)", "calls": calls, "sec": round(time.time() - t0, 1)}


if __name__ == "__main__":
    import asyncio

    async def main():
        async with Hub([{"path": "server.py"}]) as hub:
            print(json.dumps(await ask(hub, "gemma4:e4b", " ".join(sys.argv[1:]) or "오늘 점심 뭐야?"),
                             ensure_ascii=False, indent=1))

    asyncio.run(main())
