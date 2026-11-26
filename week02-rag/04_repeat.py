"""04. 같은 설정을 5번 돌리면 점수가 얼마나 흔들리나 (+ temperature 0이면?).

실행: EMBED=ollama LLM_PROVIDER=ollama python 04_repeat.py            → repeat.json (기본 temperature 0.8)
      OLLAMA_TEMPERATURE=0 ... python 04_repeat.py --runs 1 --out repeat_t0.json
      ... python 04_repeat.py --quote --out repeat_quote.json   (답에 근거 문장을 같이 쓰게 하면 나아지나)
"""

import argparse
import json
from pathlib import Path

from _setup import llm
from rag import Index, ask, chunk

HERE = Path(__file__).parent
ap = argparse.ArgumentParser()
ap.add_argument("--runs", type=int, default=5)
ap.add_argument("--out", default="repeat.json")
ap.add_argument("--quote", action="store_true")
a = ap.parse_args()
DOC = (HERE / "docs/haneul_policy.md").read_text(encoding="utf-8")
QUESTIONS = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))
c100, c100o, head = Index(chunk(DOC, 100)), Index(chunk(DOC, 100, overlap=30)), Index(chunk(DOC))
SETS = {
    "100자": (c100, 2),
    "100자+겹침30": (c100o, 2),
    "제목 k=1": (head, 1),
    "제목 k=2": (head, 2),
    "제목 k=4": (head, 4),
}
if a.quote:
    SETS = {"제목 k=2 근거 문장": (head, 2)}


def answer(q, ctx):
    if not a.quote:
        return ask(llm, q, ctx)
    p = (
        "아래 규정만 보고 답해. 답에 근거가 된 규정 문장을 그대로 함께 써. 규정에 없으면 '모름'.\n\n"
        + "\n---\n".join(ctx)
    )
    return llm.chat([{"role": "user", "content": p + f"\n\n질문: {q}"}]).text.strip()


CTX = {
    name: [ix.search(q["q"], k=k) for q in QUESTIONS] for name, (ix, k) in SETS.items()
}  # 검색은 매번 같다

out = {"provider": llm.name, "model": llm.model, "runs": a.runs, "scores": {}, "per_q": {}}
for name in SETS:
    scores, hits = [], [0] * len(QUESTIONS)
    for _ in range(a.runs):
        ok = [
            all(w in answer(q["q"], ctx) for w in q["keys"])
            for q, ctx in zip(QUESTIONS, CTX[name], strict=True)
        ]
        scores.append(sum(ok))
        hits = [h + o for h, o in zip(hits, ok, strict=True)]
    out["scores"][name], out["per_q"][name] = (
        scores,
        dict(zip((q["q"] for q in QUESTIONS), hits, strict=True)),
    )
    print(f"{name:10} {scores}  평균 {sum(scores) / len(scores):.1f}")
(HERE / a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
