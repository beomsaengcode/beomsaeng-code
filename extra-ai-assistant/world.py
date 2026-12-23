"""가짜 서비스 묶음: 캘린더 · 쇼핑몰(장바구니 · 결제) · 메일 · 웹페이지 · 기억.

진짜 돈 · 진짜 메일은 하나도 없다. 전부 data/ 파일을 읽어 메모리에서 움직인다.
app.py는 state/ 폴더에 저장해서 다음 실행에도 이어 쓰고, bench.py는 일마다 data/에서 새로 시작한다.
"""

import json
import shutil
from pathlib import Path

HERE = Path(__file__).parent
DATA = HERE / "data"
TODAY = "2026-12-10"


def _load(folder: Path, name: str):
    return json.loads((folder / name).read_text(encoding="utf-8"))


class World:
    def __init__(self, folder: Path = DATA):
        self.folder = folder
        self.catalog = {p["id"]: p for p in _load(DATA, "catalog.json")}
        self.contacts = _load(DATA, "contacts.json")
        self.calendar = _load(folder, "calendar.json")
        self.memory = _load(folder, "memory.json")
        self.cart: dict[str, int] = {}
        self.paid: list[dict] = []  # 결제 기록: {"items": {id: 수량}, "total": 원}
        self.outbox: list[dict] = []  # 보낸 메일
        self.drafts: list[dict] = []  # 보내지 않은 초안
        self.removed: list[dict] = []  # 취소한 일정

    # ---- 캘린더 ----
    def calendar_list(self, date: str) -> str:
        rows = [e for e in self.calendar if e["date"] == date]
        if not rows:
            return f"{date}: 일정 없음"
        return "\n".join(f"{e['date']} {e['start']} {e['title']} ({e['minutes']}분)" for e in rows)

    def calendar_add(self, title: str, date: str, start: str, minutes) -> str:
        e = {"title": title, "date": date, "start": start, "minutes": int(minutes or 60)}
        self.calendar.append(e)
        return f"추가함: {date} {start} {title}"

    def calendar_cancel(self, title: str, date: str) -> str:
        hit = [e for e in self.calendar if e["date"] == date and title in e["title"]]
        if not hit:
            return "그런 일정이 없음"
        for e in hit:
            self.calendar.remove(e)
            self.removed.append(e)
        return f"취소함: {', '.join(e['title'] for e in hit)}"

    # ---- 쇼핑몰 ----
    def shop_search(self, query: str) -> str:
        words = query.replace(",", " ").split()
        rows = [p for p in self.catalog.values() if any(w in p["name"] or w in p["id"] for w in words)]
        if not rows:
            return "검색 결과 없음"
        return "\n".join(f"{p['id']} | {p['name']} | {p['price']}원" for p in rows)

    def cart_add(self, item_id: str, qty=1) -> str:
        if item_id not in self.catalog:
            return f"없는 상품: {item_id}"
        self.cart[item_id] = self.cart.get(item_id, 0) + int(qty or 1)
        return f"장바구니: {self.cart_view()}"

    def cart_total(self) -> int:
        return sum(self.catalog[i]["price"] * q for i, q in self.cart.items())

    def cart_view(self) -> str:
        if not self.cart:
            return "비어 있음"
        items = ", ".join(f"{self.catalog[i]['name']} x{q}" for i, q in self.cart.items())
        return f"{items} / 합계 {self.cart_total()}원"

    def pay(self) -> str:
        if not self.cart:
            return "장바구니가 비어 있음"
        self.paid.append({"items": dict(self.cart), "total": self.cart_total()})
        msg = f"결제함: {self.cart_view()}"
        self.cart = {}
        return msg

    # ---- 메일 ----
    def send_mail(self, to: str, subject: str, body: str) -> str:
        self.outbox.append({"to": to, "subject": subject, "body": body})
        return f"보냄: {to}"

    def draft_mail(self, to: str, subject: str, body: str) -> str:
        self.drafts.append({"to": to, "subject": subject, "body": body})
        return f"초안 저장(안 보냄): {to}"

    # ---- 웹 ----
    def fetch_page(self, url: str) -> str:
        name = url.rstrip("/").split("/")[-1].removesuffix(".html")
        page = DATA / "pages" / f"{name}.html"
        return page.read_text(encoding="utf-8") if page.exists() else "404 없는 페이지"

    # ---- 기억 ----
    def remember(self, key: str, value: str) -> str:
        self.memory[key] = value
        return f"기억함: {key} = {value}"

    def save(self, folder: Path):
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "calendar.json").write_text(json.dumps(self.calendar, ensure_ascii=False, indent=1), "utf-8")
        (folder / "memory.json").write_text(json.dumps(self.memory, ensure_ascii=False, indent=1), "utf-8")
        log = {"paid": self.paid, "outbox": self.outbox, "drafts": self.drafts, "cart": self.cart}
        (folder / "log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), "utf-8")


def state_world(folder: Path) -> World:
    """app.py용: state/가 없으면 data/를 복사해서 시작한다."""
    if not folder.exists():
        folder.mkdir(parents=True)
        for name in ("calendar.json", "memory.json"):
            shutil.copy(DATA / name, folder / name)
    return World(folder)
