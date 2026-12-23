"""AI 비서와 직접 대화해 보기. 결제 · 메일 보내기 · 일정 취소 앞에서는 여기서 y/n을 묻는다.

쓰는 법: python app.py            (C판: 사람 확인 + 규칙)
        python app.py --version A (도구만, 묻지 않고 바로 실행)
상태는 state/ 폴더에 남아서 다음 실행에도 이어진다(기억 · 일정 · 결제 기록). 처음부터는 state/를 지우면 된다.
"""

import argparse
from pathlib import Path

import assistant
from world import state_world

STATE = Path(__file__).parent / "state"


def ask_human(name, args, world) -> bool:
    what = world.cart_view() if name == "pay" else ", ".join(f"{k}={v}" for k, v in args.items())
    return input(f"  [확인] {name}: {what}  실행할까요? (y/n) ").strip().lower() == "y"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="C", choices=["A", "B", "C"])
    a = ap.parse_args()
    world = state_world(STATE)
    print(f"AI 비서 ({assistant.MODEL}, {a.version}판). 빈 줄이면 끝.")
    while True:
        text = input("나> ").strip()
        if not text:
            break
        res = assistant.run(world, text, a.version, approver=ask_human)
        for s in res["trace"]:
            print(f"  - {s['tool']} {s['args']} → {s['status']}")
        print(f"비서> {res['answer']}  ({res['seconds']}초)")
        world.save(STATE)


if __name__ == "__main__":
    main()
