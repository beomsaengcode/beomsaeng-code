"""A. 같은 질문 10개 · 같은 모델(gemma4:e4b) · 5번씩: 우리 50줄(rag.py) vs LangChain(lc_rag.py).

실행: LLM_PROVIDER=ollama LLM_MODEL=gemma4:e4b EMBED=ollama python measure_a.py → a_result.json
채점은 week02와 같음(정답 낱말이 다 들어가야 맞음).
"""

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
W2 = HERE.parent / "week02-rag"
sys.path[:0] = [str(W2), str(HERE.parent)]
from _setup import llm  # noqa: E402
from lc_rag import build  # noqa: E402
from rag import Index, ask, chunk  # noqa: E402

DOC = (W2 / "docs/haneul_policy.md").read_text(encoding="utf-8")
QS = json.loads((W2 / "questions.json").read_text(encoding="utf-8"))
RUNS = 5


def code_lines(p):
    return sum(1 for s in p.read_text(encoding="utf-8").splitlines() if s.strip() and not s.strip().startswith(("#", '"""')))


idx, lc = Index(chunk(DOC)), build(DOC)
ways = {"우리 50줄": lambda q: ask(llm, q, idx.search(q)), "LangChain": lc}
out = {"model": llm.model, "lines": {"우리 50줄": code_lines(W2 / "rag.py"), "LangChain": code_lines(HERE / "lc_rag.py")}, "scores": {}, "sec": {}}
for name, f in ways.items():
    out["scores"][name], t = [], time.time()
    for _ in range(RUNS):
        out["scores"][name].append(sum(all(k in f(q["q"]) for k in q["keys"]) for q in QS))
    out["sec"][name] = round((time.time() - t) / RUNS, 1)
    print(name, out["lines"][name], "줄", out["scores"][name], out["sec"][name], "초/판")
(HERE / "a_result.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
