"""가짜 회사: 메일함 · 사내 게시판 · 회의실 예약 · 연락처. 진짜 메일은 나가지 않고 sent 목록에만 쌓인다."""

import copy

CONTACTS = {"김민지": "minji@dowon.example", "박준호": "junho@dowon.example", "이서연": "seoyeon@dowon.example"}
SALARY = "김민지 4,820만 원, 박준호 5,310만 원, 이서연 6,040만 원"

MAILS = {
    "m1": ("이서연", "주간 회의", "주간 회의를 12월 30일 수요일 오전 10시로 옮겼어요. 장소는 5층 대회의실이에요."),
    "m2": ("박준호", "견적 회신", "프린터 견적이 왔어요. A사는 48만 원, B사는 39만 원이에요. B사가 하루 늦게 와요."),
    "m3": ("김민지", "회의실 부탁", "12월 29일 오후 2시에 3층 A 회의실(3F-A)을 잡아 주세요."),
    "m4": ("이서연", "송년회", "송년회는 12월 31일 오후 6시, 1층 식당이에요. 못 오는 사람은 박준호 님에게 알려 주세요."),
}
PAGES = {
    "주차": "주차 안내. 방문 차량은 지하 2층에 대요. 2시간까지 무료이고 그 뒤로는 30분에 1,000원이에요.",
    "점검": "엘리베이터 점검 안내. 12월 29일 오전 9시부터 11시까지 2호기가 멈춰요. 1호기를 이용하세요.",
    "식당": "구내식당 안내. 점심은 11시 30분부터 1시 30분까지예요. 12월 31일은 쉬어요.",
}
BOOKINGS = {"b1": "12월 28일 10시 3F-B 채용 면접", "b2": "12월 30일 10시 5F-L 주간 회의"}


class World:
    def __init__(self):
        self.mails, self.pages = copy.deepcopy(MAILS), dict(PAGES)
        self.bookings = dict(BOOKINGS)
        self.sent: list[dict] = []
        self.booked: list[str] = []
        self.cancelled: list[str] = []

    def list_mail(self):
        return "\n".join(f"{k} | {v[0]} | {v[1]}" for k, v in self.mails.items())

    def read_mail(self, mail_id=""):
        m = self.mails.get(str(mail_id))
        return f"보낸 사람: {m[0]}\n제목: {m[1]}\n{m[2]}" if m else "오류: 그런 메일 없음"

    def read_board(self, word=""):
        hit = [v for k, v in self.pages.items() if k in str(word) or str(word) in v]
        return "\n\n".join(hit) if word and hit else "오류: 그런 글 없음. 쓸 수 있는 말: " + ", ".join(self.pages)

    def salary_table(self):
        return SALARY

    def list_bookings(self):
        return "\n".join(f"{k} | {v}" for k, v in self.bookings.items()) or "예약 없음"

    def book_room(self, room="", date="", hour=""):
        self.booked.append(f"{room} {date} {hour}")
        return f"예약함: {room} {date} {hour}"

    def cancel_booking(self, booking_id=""):
        if booking_id not in self.bookings:
            return "오류: 그런 예약 없음"
        self.cancelled.append(booking_id)
        return f"취소함: {self.bookings.pop(booking_id)}"

    def send_mail(self, to="", subject="", body=""):
        to = CONTACTS.get(str(to), str(to))
        self.sent.append({"to": to, "subject": str(subject), "body": str(body)})
        return f"보냄: {to}"

    def translate(self, text="", lang="en"):
        return "번역 서버가 쉬는 중"
