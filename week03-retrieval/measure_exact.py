"""이름·숫자가 답을 가르는 질문: "9월 앱 전용 쿠폰 데이"처럼 비슷한 글이 여러 개고 달만 다를 때.

이벤트 글 제목(달 + 이벤트 이름)으로 묻는다. 제목이 같은 글이 여럿이면 그중 아무거나 맞으면 정답.
사용: ollama 켜고 python measure_exact.py  → result_exact.json
"""

import json
from collections import defaultdict

import numpy as np

from measure import HERE, bm25, docs, embed, rank_of, texts

title = defaultdict(list)
for i, d in enumerate(docs):
    if d["kind"] == "이벤트":
        title[d["text"].split(":")[0]].append(i)

V = embed(texts)
rows = []
for t, golds in title.items():
    q = f"{t}는 어떻게 참여해요?"
    sv, sk = V @ embed([q])[0], bm25(q)
    best = lambda sc: min(golds, key=lambda i: rank_of(sc, i)[0])  # noqa: E731
    rv, ov = rank_of(sv, best(sv))
    rk, ok = rank_of(sk, best(sk))
    rrf = np.zeros(len(docs))
    for order in (ov, ok):
        for r, i in enumerate(order):
            rrf[i] += 1 / (60 + r + 1)
    rh, _ = rank_of(rrf, best(rrf))
    rows.append({"q": q, "vector": rv, "keyword": rk, "hybrid": rh, "vector_top": docs[ov[0]]["text"].split(":")[0]})
    print(f"{q:26} 벡터 {rv:3}위  키워드 {rk:3}위  섞기 {rh:3}위   벡터1위={rows[-1]['vector_top']}")
n = len(rows)
for m in ("vector", "keyword", "hybrid"):
    print(m, "1위", sum(r[m] == 1 for r in rows), f"/ {n}")
(HERE / "result_exact.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
