"""03. 연습 문제 1~3을 숫자로: 겹치기, 조각 개수 k, 틀린 2개는 검색 탓인가 답 탓인가.

실행: EMBED=ollama LLM_PROVIDER=ollama python 03_exercises.py   → exercises.json
채점은 02와 같다: 답에 정답 낱말이 모두 들어 있어야 맞음.
"""

import json
from pathlib import Path

from _setup import llm
from rag import Index, ask, chunk

HERE = Path(__file__).parent
if llm.name == "offline":
    raise SystemExit("실제 모델이 필요해요: LLM_PROVIDER=ollama (무료) 또는 API 키를 쓰세요.")
DOC = (HERE / "docs/haneul_policy.md").read_text(encoding="utf-8")
QUESTIONS = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))


def score(index, k):
    rows = []
    for q in QUESTIONS:
        ctx = index.search(q["q"], k=k)
        a = ask(llm, q["q"], ctx)
        found = all(any(w in c for c in ctx) for w in q["keys"])  # 정답 낱말이 찾은 조각 안에 있나
        rows.append(
            {"q": q["q"], "answer": a, "ok": all(w in a for w in q["keys"]), "found": found, "context": ctx}
        )
    return {"ok": sum(r["ok"] for r in rows), "found": sum(r["found"] for r in rows), "rows": rows}


out = {"provider": llm.name, "model": llm.model}
# 1. 100자에 30자 겹치기
c100 = Index(chunk(DOC, 100))
out["1 겹치기"] = {"100자": score(c100, 2), "100자+겹침30": score(Index(chunk(DOC, 100, overlap=30)), 2)}
# 2. 조각 개수 k (제목 단위)
head = Index(chunk(DOC))
out["2 조각 개수"] = {f"k={k}": score(head, k) for k in (1, 2, 4, 8)}
# 3. 틀린 질문: 검색 탓(정답 조각을 못 찾음) vs 답 탓(찾았는데 틀림)
out["3 틀린 이유"] = [
    {"q": r["q"], "이유": "답 탓" if r["found"] else "검색 탓", "answer": r["answer"]}
    for r in out["2 조각 개수"]["k=2"]["rows"]
    if not r["ok"]
]
for part in ("1 겹치기", "2 조각 개수"):
    for name, v in out[part].items():
        print(f"{part} · {name:10} 맞힘 {v['ok']:2} / {len(QUESTIONS)} · 정답 조각 찾음 {v['found']:2}")
for r in out["3 틀린 이유"]:
    print("3 ·", r["이유"], r["q"])
(HERE / "exercises.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
