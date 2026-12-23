"""최소 MCP 서버: 가짜 회사 도구 6개 (공식 mcp 파이썬 SDK 2.x).

python server.py 로 켜면 stdio(표준 입출력)로 MCP 클라이언트를 기다린다.
MCP_BARE=1 이면 같은 도구를 설명 없이(이름과 인자 이름만) 내놓는다. 측정 B용.
"""

import os
from typing import Annotated

import company
from mcp.server.mcpserver import MCPServer
from pydantic import Field

BARE = os.environ.get("MCP_BARE") == "1"


def D(text: str) -> str:  # noqa: N802
    return "" if BARE else text


def P(text: str):  # noqa: N802
    return Field() if BARE else Field(description=text)


mcp = MCPServer("company")


# --- tool: find_employee
@mcp.tool(description=D("직원 이름으로 사번을 찾는다. 연차 조회 전에 이름만 알면 먼저 부른다."))
def find_employee(name: Annotated[str, P("직원 이름, 예: 김민지")]) -> str:
    return company.find_employee(name)
# --- end


# --- tool: leave_balance
@mcp.tool(description=D("사번으로 남은 연차 일수를 본다."))
def leave_balance(emp_id: Annotated[str, P("사번, 예: E102. 이름만 알면 find_employee로 먼저 찾는다")]) -> str:
    return company.leave_balance(emp_id)
# --- end


# --- tool: list_rooms
@mcp.tool(description=D("회의실 번호와 들어가는 사람 수를 본다."))
def list_rooms() -> str:
    return company.list_rooms()
# --- end


# --- tool: book_room
@mcp.tool(description=D("회의실을 예약한다. 이미 찬 시간이면 error: conflict 를 돌려준다."))
def book_room(
    room_id: Annotated[str, P("회의실 번호: 3F-A(6명), 3F-B(4명), 5F-L(대회의실 12명) 중 하나")],
    date: Annotated[str, P("날짜, YYYY-MM-DD 꼴. 예: 2026-12-24")],
    start: Annotated[str, P("시작 시각, 24시간 HH:MM 꼴, 정각이나 30분. 예: 14:00")],
    hours: Annotated[int, P("몇 시간, 1~4")],
) -> str:
    return company.book_room(room_id, date, start, hours)
# --- end


# --- tool: search_policy
@mcp.tool(description=D("사내 규정(연차, 재택, 식대, 출장비, 선물, 보안)에서 관련 문장 2개를 찾는다."))
def search_policy(query: Annotated[str, P("찾을 말, 예: 반차 몇 시간")]) -> str:
    return company.search_policy(query)
# --- end


# --- tool: lunch_menu
@mcp.tool(description=D("구내식당 점심 메뉴를 본다."))
def lunch_menu(date: Annotated[str, P("날짜, YYYY-MM-DD 꼴")]) -> str:
    return company.lunch_menu(date)
# --- end


if __name__ == "__main__":
    mcp.run("stdio")
