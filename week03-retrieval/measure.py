"""문서 100개에서 정답 문서가 몇 위로 나오나: 벡터(bge-m3) / 키워드(BM25) / 둘 섞기(RRF).

검색은 같은 입력이면 늘 같은 순위가 나온다 (주사위 없음). 그래서 한 번 재면 된다.
사용: ollama 켜고 python measure.py  → result.json
"""

import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "week02-rag"))
import os  # noqa: E402

os.environ["EMBED"] = "ollama"
from rag import embed  # noqa: E402

docs = json.loads((HERE / "docs.json").read_text(encoding="utf-8"))
qs = json.loads((HERE.parent / "week02-rag" / "questions.json").read_text(encoding="utf-8"))
texts = [d["text"] for d in docs]


def grams(s):  # 한국어는 조사가 붙어서 띄어쓰기 단위가 약하다 → 두 글자씩 끊어 센다
    s = re.sub(r"\s", "", s)
    return [s[i : i + 2] for i in range(len(s) - 1)]


TF = [Counter(grams(t)) for t in texts]
DF = Counter(g for tf in TF for g in tf)
AVG = sum(sum(tf.values()) for tf in TF) / len(TF)


def bm25(q, k1=1.2, b=0.75):
    out = []
    for tf in TF:
        n, s = sum(tf.values()), 0.0
        for g in set(grams(q)):
            if g in tf:
                idf = math.log(1 + (len(TF) - DF[g] + 0.5) / (DF[g] + 0.5))
                s += idf * tf[g] * (k1 + 1) / (tf[g] + k1 * (1 - b + b * n / AVG))
        out.append(s)
    return np.array(out)


def rank_of(scores, gold):
    order = list(np.argsort(-scores))
    return order.index(gold) + 1, order


if __name__ == "__main__":
    V = embed(texts)
    rows = []
    for q in qs:
        golds = [i for i, d in enumerate(docs) if d["kind"] == "규정" and all(k in d["text"] for k in q["keys"])]  # 답 낱말이 든 규정이 둘이면 둘 다 정답
        sv, sk = V @ embed([q["q"]])[0], bm25(q["q"])
        gold = min(golds, key=lambda i: rank_of(sv, i)[0])
        rv, ov = rank_of(sv, gold)
        rk, ok = rank_of(sk, min(golds, key=lambda i: rank_of(sk, i)[0]))
        rrf = np.zeros(len(docs))
        for order in (ov, ok):
            for r, i in enumerate(order):
                rrf[i] += 1 / (60 + r + 1)
        rh, oh = rank_of(rrf, min(golds, key=lambda i: rank_of(rrf, i)[0]))
        rows.append({"q": q["q"], "gold": docs[gold]["id"], "vector": rv, "keyword": rk, "hybrid": rh,
                     "vector_top": docs[ov[0]]["id"], "hybrid_top": docs[oh[0]]["id"]})
        print(f"{q['q'][:18]:20} 벡터 {rv:3}위  키워드 {rk:3}위  섞기 {rh:3}위   벡터1위={docs[ov[0]]['id']}")
    for m in ("vector", "keyword", "hybrid"):
        print(m, "1위", sum(r[m] == 1 for r in rows), "/ 2위 안", sum(r[m] <= 2 for r in rows), "/ 10")
    (HERE / "result.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
