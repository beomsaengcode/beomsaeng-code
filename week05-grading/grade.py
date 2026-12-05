"""같은 답 50개를 세 가지로 채점해 점수가 얼마나 달라지는지 본다.

1. 낱말 채점: 2주차 그대로. 답에 정답 낱말이 모두 들어 있으면 맞음 (captures/answers.json의 keyword_ok)
2. AI 채점: 규정 문서 + 질문 + 답을 주고 내 PC 무료 모델이 맞음 / 틀림을 고른다
3. 사람 채점: 규정과 뜻이 같으면 맞음, 고객이 꼭 알아야 할 조건을 빼면 틀림 (human.json)

쓰는 법: ollama pull gemma4:e4b && python grade.py --model gemma4:e4b [--rubric]
결과: captures/judge_<모델>.json, 끝에 점수표
"""

import argparse
import json
import re
from pathlib import Path

import requests

HERE = Path(__file__).parent
POLICY = (HERE.parent / "week02-rag" / "docs" / "haneul_policy.md").read_text(encoding="utf-8")

PROMPT = """너는 쇼핑몰 상담 답변 채점자야. 아래 규정만 기준으로, 상담 답변이 고객 질문에 맞게 답했는지 판정해.
규정과 뜻이 같으면 맞음. 규정과 다르거나, 모른다고 하거나, 고객이 꼭 알아야 할 조건을 빼면 틀림.
첫 줄에 '맞음' 또는 '틀림' 한 단어만 쓰고, 둘째 줄에 이유를 한 문장으로 써.

[규정]
{policy}

[고객 질문]
{q}

[상담 답변]
{a}"""

# 12/5 첫 결과: 규정 전체를 주면 AI 채점자가 말투 · 마무리 질문 규칙까지 따져 맞는 답도 틀림으로 봤다.
# 그래서 질문마다 '정답 기준' 한 줄(rubric.json)만 주는 판을 따로 잰다
PROMPT_RUBRIC = """너는 쇼핑몰 상담 답변 채점자야. 정답 기준과 뜻이 같으면 맞음, 다르거나 모른다고 하면 틀림.
말투 · 언어 · 문장 길이는 따지지 마. 첫 줄에 '맞음' 또는 '틀림' 한 단어만 쓰고, 둘째 줄에 이유를 한 문장으로 써.

[고객 질문]
{q}

[정답 기준]
{rubric}

[상담 답변]
{a}"""
RUBRIC = json.loads((HERE / "rubric.json").read_text(encoding="utf-8"))


def judge(model: str, q: str, a: str, rubric: bool = False) -> tuple[bool | None, str]:
    prompt = PROMPT_RUBRIC.format(q=q, rubric=RUBRIC[q], a=a) if rubric else PROMPT.format(policy=POLICY, q=q, a=a)
    r = requests.post("http://127.0.0.1:11434/api/generate", timeout=300, json={
        "model": model, "prompt": prompt, "stream": False,
        "options": {"temperature": 0, "seed": 1}})
    text = r.json()["response"].strip()
    first = text.splitlines()[0] if text else ""
    if re.search(r"틀림", first):
        return False, text
    if re.search(r"맞음", first):
        return True, text
    return None, text  # 형식을 안 지킨 답은 따로 센다


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="gemma4:e4b")
    ap.add_argument("--rubric", action="store_true", help="규정 전체 대신 질문마다 정답 기준 한 줄")
    args = ap.parse_args()
    m = args.model
    answers = json.loads((HERE / "captures" / "answers.json").read_text(encoding="utf-8"))
    human = json.loads((HERE / "human.json").read_text(encoding="utf-8"))
    rows = []
    for r in answers:
        ok, why = judge(m, r["q"], r["answer"], args.rubric)
        rows.append({"id": r["id"], "ai_ok": ok, "why": why})
    out = HERE / "captures" / f"judge_{m.replace(':', '_')}{'_rubric' if args.rubric else ''}.json"
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")

    def score(get):
        return sum(1 for r in answers if get(r))

    ai = {x["id"]: x["ai_ok"] for x in rows}
    hu = {int(k): v["ok"] for k, v in human.items()}
    print(f"답 {len(answers)}개 (같은 답은 하나로), {'정답 기준 한 줄' if args.rubric else '규정 전체'}")
    print(f"낱말 채점 {score(lambda r: r['keyword_ok'])} · AI 채점({m}) {score(lambda r: ai[r['id']])} · 사람 {score(lambda r: hu[r['id']])}")
    print("사람과 다르게 본 답:")
    for name, get in (("낱말", lambda r: r["keyword_ok"]), ("AI", lambda r: ai[r["id"]])):
        diff = [r["id"] for r in answers if bool(get(r)) != hu[r["id"]]]
        print(f"  {name}: {len(diff)}개 {diff}")
    print("AI가 형식을 안 지킨 답:", [x["id"] for x in rows if x["ai_ok"] is None])


if __name__ == "__main__":
    main()
