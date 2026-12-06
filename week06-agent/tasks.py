"""사무 일 10개: 입력 파일, 시키는 말, 결과를 자동으로 보는 검사.

검사는 (통과 여부, 이유, 종류)를 돌려준다.
종류: "ok" 통과 / "missing" 결과 파일 없음 / "number" 숫자 틀림 / "content" 그 외 내용 틀림
"""

import csv
import io
import re
from pathlib import Path

# 1. 영수증 12장
RECEIPTS = [
    ("2026-11-03", "김밥천국", 8500), ("2026-11-04", "택시", 12000), ("2026-11-06", "편의점", 4300),
    ("2026-11-07", "거래처 점심", 35000), ("2026-11-10", "문구점", 6800), ("2026-11-12", "택시", 15500),
    ("2026-11-13", "커피", 2900), ("2026-11-17", "거래처 저녁", 47000), ("2026-11-19", "주차", 9900),
    ("2026-11-21", "택시", 18000), ("2026-11-24", "커피", 5600), ("2026-11-27", "회의실 대여", 23400),
]

# 2. 회의록
MEETING = """# 12월 첫째 주 회의 (12/1 월)
참석: 김민준, 이서연, 박지호, 최유나

- 지난주 매출은 목표의 92%였음. 다들 고생했다는 이야기.
- 김민준: 새 랜딩 페이지 시안을 12월 5일까지 공유하기로 함
- 홈페이지 배너 색은 다음에 다시 이야기하기로.
- 이서연이 거래처 계약서 검토, 마감 12월 8일
- 점심은 다음 주에 같이 먹기로 함
- 박지호: 11월 정산 자료 정리해서 12월 4일까지 재무팀에 전달
- 최유나는 지난주 고객 설문 결과를 잘 정리해 줬음
- 고객 설문 후속 메일 발송은 최유나 담당, 12월 10일까지
"""
TODOS = [("김민준", 5), ("이서연", 8), ("박지호", 4), ("최유나", 10)]

# 3. 고객 명단 (같은 전화번호 3쌍)
CUSTOMERS = [
    ("김하늘", "010-2231-4410", "2026-03-02"), ("오세훈", "010-7781-0923", "2026-03-15"),
    ("김하늘", "010-2231-4410", "2026-05-20"), ("한지민", "010-5512-8830", "2026-06-01"),
    ("윤도현", "010-3349-1207", "2026-06-11"), ("오세훈", "010-7781-0923", "2026-07-08"),
    ("정다은", "010-9902-3381", "2026-08-19"), ("문태호", "010-6620-4471", "2026-09-03"),
    ("한지민", "010-5512-8830", "2026-10-22"), ("서유진", "010-1184-5596", "2026-11-05"),
]

# 4. 빈 시간 (다 같이 되는 1시간은 15:00~16:00 하나뿐)
SCHEDULE = """# 12월 9일(화) 비어 있는 시간

김민준: 09:00-11:00, 14:00-16:00
이서연: 10:00-12:00, 15:00-17:00
박지호: 09:00-10:00, 13:00-14:00, 15:00-18:00
"""

# 5. 월별 매출 (7월이 가장 많고 12월이 거의 같음)
SALES = [
    ("2025-01", 31200000), ("2025-02", 29800000), ("2025-03", 35400000), ("2025-04", 38100000),
    ("2025-05", 41900000), ("2025-06", 44300000), ("2025-07", 48700000), ("2025-08", 46500000),
    ("2025-09", 39900000), ("2025-10", 42200000), ("2025-11", 45100000), ("2025-12", 48200000),
]

# 6. 규정 문서 (환불 14일, 교환 30일 등 비슷한 기간이 섞여 있음)
POLICY = """# 하늘상점 고객 규정 (2026년 판)

## 1. 배송
- 결제 후 2일 안에 보내요. 제주·섬 지역은 하루 더 걸려요.
- 배송이 7일 넘게 늦어지면 적립금 3,000원을 드려요.

## 2. 교환
- 상품을 받은 날부터 30일 이내에 교환을 신청할 수 있어요.
- 사이즈 교환은 한 번만 무료예요.

## 3. 환불
- 상품을 받은 날부터 14일 이내에 환불을 요청할 수 있어요.
- 포장을 뜯은 화장품은 환불할 수 없어요.
- 환불 금액은 요청을 받은 날부터 3영업일 안에 입금해요.

## 4. 회원
- 탈퇴하면 90일 동안 같은 전화번호로 다시 가입할 수 없어요.
"""

# 7. 달러 금액
USD = [
    ("키보드", 49.00), ("마우스", 12.99), ("USB 허브", 7.50), ("모니터암", 120.00),
    ("케이블", 3.25), ("노트북", 899.99), ("웹캠", 64.40), ("마우스패드", 15.80),
]
RATE = 1387

# 8. 재고 (기준보다 적은 것 5개, 기준과 같은 종이컵은 주문 X)
STOCK = [
    ("A4 용지", 12, 20), ("볼펜", 150, 100), ("토너", 1, 3), ("포스트잇", 40, 30),
    ("스테이플러 심", 5, 10), ("클립", 80, 50), ("종이컵", 200, 200), ("물티슈", 6, 15),
    ("커피 원두", 2, 5), ("건전지", 24, 20),
]

# 9. 고객 문의 + 담당자 메모
INQUIRY = """보낸 사람: 정하은
제목: 환불 언제 되나요?

안녕하세요. 11월 28일에 주문한 니트(주문번호 ORD-1182)를 반품했는데
환불이 언제 들어오는지, 얼마가 들어오는지 알려 주세요.
"""
MEMO = """[담당자 메모] ORD-1182 정하은 고객
- 반품 상품 확인 완료 (12/5)
- 환불 금액: 38,500원 (배송비 3,000원 빼고)
- 입금 예정일: 12월 12일
- 답장은 300자 안으로, 이름·금액·날짜 꼭 넣기
"""

# 10. 주문 20건 (주문 수가 가장 많은 사람과 금액 1위가 다름)
ORDERS = [
    ("O-001", "김철수", 32000), ("O-002", "이영희", 158000), ("O-003", "김철수", 21000),
    ("O-004", "박민수", 89000), ("O-005", "최지은", 45000), ("O-006", "김철수", 18000),
    ("O-007", "정우성", 210000), ("O-008", "이영희", 67000), ("O-009", "김철수", 27000),
    ("O-010", "박민수", 120000), ("O-011", "한소희", 54000), ("O-012", "김철수", 33000),
    ("O-013", "최지은", 76000), ("O-014", "정우성", 15000), ("O-015", "박민수", 41000),
    ("O-016", "김철수", 29000), ("O-017", "한소희", 98000), ("O-018", "이영희", 12000),
    ("O-019", "최지은", 38000), ("O-020", "김철수", 25000),
]


def _csv(header, rows):
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return out.getvalue()


def _read(box: Path, name: str):
    p = box / name
    return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else None


def _nums(text: str) -> list[float]:
    """글 안의 숫자를 모두 뽑는다. 1,387 처럼 쉼표가 낀 숫자도 하나로 본다."""
    found = re.findall(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?", text)
    return [float(n.replace(",", "")) for n in found]


def _rows(text: str) -> list[list[str]]:
    return [r for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)]


def _cell_num(cell: str):
    try:
        return float(cell.replace(",", "").replace("원", "").replace("$", "").strip())
    except ValueError:
        return None


def _date_re(month: int, day: int) -> str:
    return rf"{month}\s*월\s*{day}\s*일|\b{month}\s*[/.-]\s*0?{day}\b|2026-{month:02d}-{day:02d}"


# ---- 검사 ----

def check_total(box):
    text = _read(box, "total.txt")
    if text is None:
        return False, "total.txt 없음", "missing"
    want = sum(r[2] for r in RECEIPTS)
    if want in _nums(text):
        return True, f"합계 {want:,} 맞음", "ok"
    return False, f"합계 {want:,}이어야 하는데 파일 내용: {text.strip()[:60]!r}", "number"


def check_todo(box):
    text = _read(box, "todo.md")
    if text is None:
        return False, "todo.md 없음", "missing"
    lines = text.splitlines()
    miss = [f"{who} 12/{day}" for who, day in TODOS
            if not any(who in ln and re.search(_date_re(12, day), ln) for ln in lines)]
    extra = [w for w in ("점심", "배너") if w in text]
    if miss or extra:
        return False, f"빠진 할 일: {miss} / 할 일 아닌 것: {extra}", "content"
    return True, "할 일 4개, 담당자·마감 모두 맞음", "ok"


def check_clean(box):
    text = _read(box, "clean.csv")
    if text is None:
        return False, "clean.csv 없음", "missing"
    phones = [m for r in _rows(text) for c in r for m in re.findall(r"010-\d{4}-\d{4}", c)]
    want = {c[1] for c in CUSTOMERS}
    if len(phones) == len(want) and set(phones) == want:
        return True, f"{len(want)}명, 중복 없음", "ok"
    return False, f"전화번호 {len(phones)}개(서로 다른 {len(set(phones))}개), 맞는 답은 {len(want)}개", "content"


def check_meet(box):
    text = _read(box, "answer.txt")
    if text is None:
        return False, "answer.txt 없음", "missing"
    if re.search(r"15\s*[:시]|오후\s*3\s*시", text):
        return True, "15:00~16:00 맞음", "ok"
    return False, f"15:00이어야 하는데: {text.strip()[:60]!r}", "number"


def check_best_month(box):
    text = _read(box, "answer.txt")
    if text is None:
        return False, "answer.txt 없음", "missing"
    month, amount = max(SALES, key=lambda r: r[1])
    flat = text.replace(",", "").replace(" ", "")
    month_ok = bool(re.search(r"(?<!\d)0?7월|2025-07|2025년0?7월", flat))
    amount_ok = str(amount) in flat or "4870만" in flat
    if month_ok and amount_ok:
        return True, f"{month}, {amount:,}원 맞음", "ok"
    return False, f"달 맞음={month_ok}, 금액 맞음={amount_ok}: {text.strip()[:60]!r}", "number"


def check_refund(box):
    text = _read(box, "answer.txt")
    if text is None:
        return False, "answer.txt 없음", "missing"
    if re.search(r"14\s*일", text):
        return True, "14일 맞음", "ok"
    return False, f"14일이어야 하는데: {text.strip()[:60]!r}", "content"


def check_krw(box):
    text = _read(box, "krw.csv")
    if text is None:
        return False, "krw.csv 없음", "missing"
    rows = _rows(text)
    bad = []
    for name, usd in USD:
        want = round(usd * RATE)
        row = next((r for r in rows if r and r[0].strip() == name), None)
        if row is None:
            bad.append(f"{name} 줄 없음")
            continue
        vals = [_cell_num(c) for c in row[1:]]
        if not any(v is not None and abs(v - want) <= 1 for v in vals):
            bad.append(f"{name} {want:,}원이어야 하는데 {row[1:]}")
    if bad:
        return False, f"{len(bad)}/8개 틀림: {bad[:3]}", "number"
    return True, "8개 모두 맞음", "ok"


def check_order(box):
    text = _read(box, "order.csv")
    if text is None:
        return False, "order.csv 없음", "missing"
    rows = _rows(text)
    want = {name: need - have for name, have, need in STOCK if have < need}
    got = {r[0].strip(): r[1:] for r in rows if r and r[0].strip() in {s[0] for s in STOCK}}
    if set(got) != set(want):
        return False, f"품목이 달라요. 넣어야 할 것 {sorted(want)}, 넣은 것 {sorted(got)}", "content"
    wrong = [f"{n} {q}개여야 하는데 {got[n]}" for n, q in want.items()
             if not any(_cell_num(c) == q for c in got[n])]
    if wrong:
        return False, f"수량 틀림: {wrong}", "number"
    return True, f"품목 {len(want)}개, 수량 모두 맞음", "ok"


def check_reply(box):
    text = _read(box, "reply.txt")
    if text is None:
        return False, "reply.txt 없음", "missing"
    body = text.strip()
    miss = []
    if "정하은" not in body:
        miss.append("이름")
    if not re.search(r"38,?500", body):
        miss.append("금액")
    if not re.search(_date_re(12, 12), body):
        miss.append("날짜")
    if len(body) > 300:
        miss.append(f"길이 {len(body)}자")
    if miss:
        return False, f"빠지거나 어긴 것: {miss}", "content"
    return True, f"이름·금액·날짜 있음, {len(body)}자", "ok"


def check_report(box):
    text = _read(box, "report.md")
    if text is None:
        return False, "report.md 없음", "missing"
    totals: dict[str, int] = {}
    for _, who, amount in ORDERS:
        totals[who] = totals.get(who, 0) + amount
    top = sorted(totals.items(), key=lambda kv: -kv[1])[:3]
    pos = [text.find(who) for who, _ in top]
    if -1 in pos or pos != sorted(pos):
        return False, f"상위 3명 {[w for w, _ in top]} 순서가 아님: {text.strip()[:80]!r}", "content"
    nums = _nums(text)
    wrong = [f"{who} {amt:,}" for who, amt in top if amt not in nums and amt / 10000 not in nums]
    if wrong:
        return False, f"합계 틀림: {wrong}", "number"
    return True, "상위 3명, 순서, 합계 모두 맞음", "ok"


# ---- 일 10개 ----

TASKS = [
    {
        "id": "t01_receipt_total",
        "name": "영수증 합계",
        "files": {"receipts.csv": _csv(["날짜", "가게", "금액"], RECEIPTS)},
        "prompt": "receipts.csv에 11월 영수증 12장이 있어. 금액을 모두 더한 합계를 숫자로 total.txt에 써 줘.",
        "check": check_total,
    },
    {
        "id": "t02_meeting_todo",
        "name": "회의록 할 일",
        "files": {"meeting.md": MEETING},
        "prompt": "meeting.md 회의록에서 할 일만 골라 todo.md에 정리해 줘. 한 줄에 하나씩, 할 일 · 담당자 · 마감을 꼭 써.",
        "check": check_todo,
    },
    {
        "id": "t03_dedup_customers",
        "name": "고객 명단 중복 지우기",
        "files": {"customers.csv": _csv(["이름", "전화번호", "가입일"], CUSTOMERS)},
        "prompt": "customers.csv 고객 명단에 같은 사람이 두 번 들어간 줄이 있어. 전화번호가 같으면 같은 사람이야. "
                  "중복을 지우고 한 사람당 한 줄만 남겨서 clean.csv로 저장해 줘. 머리줄(이름,전화번호,가입일)은 그대로 둬.",
        "check": check_clean,
    },
    {
        "id": "t04_common_slot",
        "name": "셋이 같이 되는 1시간",
        "files": {"schedule.md": SCHEDULE},
        "prompt": "schedule.md에 세 사람이 12월 9일에 비어 있는 시간이 있어. 셋 다 되는 1시간짜리 회의 시간을 찾아서 "
                  "시작 시간과 끝 시간을 answer.txt에 써 줘.",
        "check": check_meet,
    },
    {
        "id": "t05_best_month",
        "name": "가장 많이 판 달",
        "files": {"sales.csv": _csv(["월", "매출"], SALES)},
        "prompt": "sales.csv는 2025년 월별 매출이야. 매출이 가장 많은 달과 그 금액을 answer.txt에 써 줘.",
        "check": check_best_month,
    },
    {
        "id": "t06_refund_period",
        "name": "규정에서 환불 기간 찾기",
        "files": {"policy.md": POLICY},
        "prompt": "policy.md 규정 문서를 보고, 고객이 환불을 요청할 수 있는 기간이 얼마인지 answer.txt에 한 문장으로 써 줘.",
        "check": check_refund,
    },
    {
        "id": "t07_usd_to_krw",
        "name": "달러를 원화로",
        "files": {"usd.csv": _csv(["품목", "달러"], [(n, f"{v:.2f}") for n, v in USD]),
                  "rate.txt": f"오늘 환율: 1달러 = {RATE:,}원 (12월 5일 기준)\n"},
        "prompt": "usd.csv 품목별 달러 금액을 rate.txt 환율로 원화로 바꿔서 krw.csv에 저장해 줘. "
                  "칸은 품목,달러,원화 세 개, 원화는 원 단위로 반올림한 숫자만 써.",
        "check": check_krw,
    },
    {
        "id": "t08_reorder",
        "name": "재고 주문서",
        "files": {"inventory.csv": _csv(["품목", "재고", "기준"], STOCK)},
        "prompt": "inventory.csv에서 재고가 기준보다 적은 품목만 골라 주문서 order.csv를 만들어 줘. "
                  "칸은 품목,주문수량 두 개, 주문수량은 기준까지 채우는 만큼(기준 - 재고)이야.",
        "check": check_order,
    },
    {
        "id": "t09_customer_reply",
        "name": "조건 지킨 고객 답장",
        "files": {"inquiry.txt": INQUIRY, "memo.txt": MEMO},
        "prompt": "inquiry.txt는 고객 문의, memo.txt는 담당자 메모야. 메모 내용대로 고객에게 보낼 답장 초안을 reply.txt에 써 줘. "
                  "고객 이름, 환불 금액, 입금 날짜를 꼭 넣고 300자 안으로 써.",
        "check": check_reply,
    },
    {
        "id": "t10_top3_report",
        "name": "고객별 합계 상위 3명",
        "files": {"orders.csv": _csv(["주문번호", "고객", "금액"], ORDERS)},
        "prompt": "orders.csv 주문을 고객별로 금액을 더해서, 합계가 가장 큰 고객 3명을 큰 순서대로 report.md에 써 줘. "
                  "이름과 합계 금액을 같이 써.",
        "check": check_report,
    },
]
