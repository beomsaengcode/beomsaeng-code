"""가짜 회사 자료와 도구 몸통. MCP 서버(server.py)와 MCP 없는 직접 연결(handwritten.py)이 같이 쓴다."""

import re

EMPLOYEES = {"E102": ("김민지", 7.5), "E117": ("박준호", 3.0), "E131": ("이서연", 12.0), "E145": ("최도윤", 0.5)}
ROOMS = {"3F-A": "3층 A 회의실, 6명", "3F-B": "3층 B 회의실, 4명", "5F-L": "5층 대회의실, 12명"}
BOOKED = {("3F-A", "2026-12-23", 14), ("3F-A", "2026-12-23", 15)}  # 내일 오후 2~4시는 이미 찼음
POLICY = [
    "연차는 하루, 반차(4시간), 반반차(2시간) 단위로 쓸 수 있다. 반반차는 오전 9시 또는 오후 4시 시작만 된다.",
    "재택근무는 주 2회까지 신청할 수 있다. 전날 오후 6시까지 팀장에게 메신저로 알린다.",
    "야근 식대는 오후 8시 이후까지 일한 날 1만 2천 원까지 법인카드로 쓸 수 있다.",
    "출장비는 다녀온 뒤 7일 안에 영수증을 붙여 경비 시스템에 올린다. 늦으면 다음 달로 넘어간다.",
    "명절 선물은 3만 원 넘는 것을 거래처에서 받으면 바로 윤리팀에 알린다.",
    "노트북을 잃어버리면 1시간 안에 보안팀(내선 119)에 알린다.",
]
LUNCH = {"2026-12-22": "김치찌개, 계란말이", "2026-12-23": "돈가스, 우동", "2026-12-24": "비빔밥, 미역국",
         "2026-12-25": "성탄절이라 구내식당 쉼", "2026-12-26": "제육볶음, 된장국"}
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIME = re.compile(r"^([01]\d|2[0-3]):(00|30)$")


def find_employee(name: str) -> str:
    hits = [f"{eid} {n}" for eid, (n, _) in EMPLOYEES.items() if name and name in n]
    return ", ".join(hits) if hits else "error: no employee"


def leave_balance(emp_id: str) -> str:
    if emp_id not in EMPLOYEES:
        return "error: invalid emp_id"
    name, days = EMPLOYEES[emp_id]
    return f"{emp_id} {name}: 남은 연차 {days:g}일"


def list_rooms() -> str:
    return "\n".join(f"{rid}: {desc}" for rid, desc in ROOMS.items())


def book_room(room_id: str, date: str, start: str, hours: int) -> str:
    if room_id not in ROOMS:
        return "error: invalid room_id"
    if not DATE.match(str(date)):
        return "error: invalid date"
    if not TIME.match(str(start)):
        return "error: invalid start"
    try:
        hours = int(hours)
    except (TypeError, ValueError):
        return "error: invalid hours"
    if not 1 <= hours <= 4:
        return "error: invalid hours"
    h = int(start[:2])
    if any((room_id, date, h + i) in BOOKED for i in range(hours)):
        return "error: conflict"
    return f"booked: {room_id} {date} {start} {hours}h"


def _grams(s: str) -> set[str]:
    s = re.sub(r"\s", "", s)
    return {s[i:i + 2] for i in range(len(s) - 1)}


def search_policy(query: str) -> str:
    q = _grams(query)
    ranked = sorted(POLICY, key=lambda p: -len(q & _grams(p)))
    return "\n".join(ranked[:2])


def lunch_menu(date: str) -> str:
    if not DATE.match(str(date)):
        return "error: invalid date"
    return LUNCH.get(date, "error: no menu")
