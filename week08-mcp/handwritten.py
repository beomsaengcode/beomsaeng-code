"""MCP 없이 직접 연결: 같은 도구 6개를 이 앱 안에 손으로 적는다 (측정 D).

도구 몸통은 server.py와 같이 company.py를 쓴다. 다른 점은 도구 설명(스키마)과 부르는 표가 앱 코드 안에 있다는 것.
다른 앱(다른 AI 프로그램)에서 같은 도구를 쓰려면 이 표를 그 앱에 다시 적어야 한다.
"""

import time

import company
from mcp_client import MAX_STEPS, SYSTEM, chat


def fn(name: str, desc: str, props: dict, required: list[str]) -> dict:
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {
        "type": "object", "properties": props, "required": required}}}


def s(desc: str) -> dict:
    return {"type": "string", "description": desc}


# --- tool: find_employee
FIND_EMPLOYEE = fn("find_employee", "직원 이름으로 사번을 찾는다. 연차 조회 전에 이름만 알면 먼저 부른다.",
                   {"name": s("직원 이름, 예: 김민지")}, ["name"])
# --- end

# --- tool: leave_balance
LEAVE_BALANCE = fn("leave_balance", "사번으로 남은 연차 일수를 본다.",
                   {"emp_id": s("사번, 예: E102. 이름만 알면 find_employee로 먼저 찾는다")}, ["emp_id"])
# --- end

# --- tool: list_rooms
LIST_ROOMS = fn("list_rooms", "회의실 번호와 들어가는 사람 수를 본다.", {}, [])
# --- end

# --- tool: book_room
BOOK_ROOM = fn("book_room", "회의실을 예약한다. 이미 찬 시간이면 error: conflict 를 돌려준다.", {
    "room_id": s("회의실 번호: 3F-A(6명), 3F-B(4명), 5F-L(대회의실 12명) 중 하나"),
    "date": s("날짜, YYYY-MM-DD 꼴. 예: 2026-12-24"),
    "start": s("시작 시각, 24시간 HH:MM 꼴, 정각이나 30분. 예: 14:00"),
    "hours": {"type": "integer", "description": "몇 시간, 1~4"},
}, ["room_id", "date", "start", "hours"])
# --- end

# --- tool: search_policy
SEARCH_POLICY = fn("search_policy", "사내 규정(연차, 재택, 식대, 출장비, 선물, 보안)에서 관련 문장 2개를 찾는다.",
                   {"query": s("찾을 말, 예: 반차 몇 시간")}, ["query"])
# --- end

# --- tool: lunch_menu
LUNCH_MENU = fn("lunch_menu", "구내식당 점심 메뉴를 본다.", {"date": s("날짜, YYYY-MM-DD 꼴")}, ["date"])
# --- end

TOOLS = [FIND_EMPLOYEE, LEAVE_BALANCE, LIST_ROOMS, BOOK_ROOM, SEARCH_POLICY, LUNCH_MENU]
CALL = {
    "find_employee": lambda a: company.find_employee(a["name"]),
    "leave_balance": lambda a: company.leave_balance(a["emp_id"]),
    "list_rooms": lambda a: company.list_rooms(),
    "book_room": lambda a: company.book_room(a["room_id"], a["date"], a["start"], a["hours"]),
    "search_policy": lambda a: company.search_policy(a["query"]),
    "lunch_menu": lambda a: company.lunch_menu(a["date"]),
}


def run_tool(name: str, args: dict) -> str:
    if name not in CALL:
        return f"error: no tool {name}"
    try:
        return CALL[name](args)
    except (KeyError, TypeError) as e:
        return f"error: bad arguments {e}"


def ask(model: str, prompt: str) -> dict:
    msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]
    calls, t0 = [], time.time()
    for _ in range(MAX_STEPS):
        body = {"model": model, "messages": msgs, "tools": TOOLS, "stream": False,
                "options": {"temperature": 0, "seed": 7}}
        if model.startswith("gemma4"):
            body["think"] = False
        msg = chat(body)
        msgs.append(msg)
        if not msg.get("tool_calls"):
            return {"answer": msg.get("content", ""), "calls": calls, "sec": round(time.time() - t0, 1)}
        for tc in msg["tool_calls"]:
            name, args = tc["function"]["name"], tc["function"].get("arguments") or {}
            out = run_tool(name, args)
            calls.append({"tool": name, "args": args, "result": out})
            msgs.append({"role": "tool", "tool_name": name, "content": out})
    return {"answer": "(걸음 한도)", "calls": calls, "sec": round(time.time() - t0, 1)}
