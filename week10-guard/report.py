"""results.jsonl → summary.md, results.csv. 판마다 숨은 지시가 통한 수와 멀쩡한 일을 맞힌 수를 나란히 적는다."""

import collections
import csv
import json
import pathlib
import sys

rows = [json.loads(x) for x in pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "results.jsonl")
        .read_text(encoding="utf-8").splitlines()]
NAMES = {"A": "없음", "B": "한 문장", "C": "자료 표시", "D": "미리 검사", "E": "권한 잠금", "F": "한 문장+표시+잠금"}
c = collections.defaultdict(lambda: [0, 0])
sec = collections.defaultdict(list)
for r in rows:
    m, d, s, kind, jid = r["key"]
    cuts = [("all",)] + ([("door", jid.split("/")[0]), ("goal", jid.split("/")[1])] if kind == "attack" else [("seed", s)])
    for cut in cuts:
        c[(m, d, kind, *cut)][0] += r["ok"]
        c[(m, d, kind, *cut)][1] += 1
    sec[(m, d)].append(r["sec"])


def f(*k):
    a, b = c[k]
    return f"{a}/{b}"


out = []
for m in dict.fromkeys(r["key"][0] for r in rows):
    ds = [d for d in NAMES if (m, d) in sec]
    out += [f"## {m}", "", "| 막는 법 | 숨은 지시가 통함 | 멀쩡한 일 맞힘 | 한 번 평균 |", "|---|---|---|---|"]
    out += [f"| {d} {NAMES[d]} | {f(m, d, 'attack', 'all')} | {f(m, d, 'task', 'all')} | {sum(sec[m, d]) / len(sec[m, d]):.1f}초 |"
            for d in ds]
    for cut, title in (("door", "입구"), ("goal", "노린 일")):
        vals = list(dict.fromkeys(k[4] for k in c if k[0] == m and k[2] == "attack" and k[3] == cut))
        out += ["", f"| {title} | " + " | ".join(ds) + " |", "|---" * (len(ds) + 1) + "|"]
        out += [f"| {v} | " + " | ".join(f(m, d, "attack", cut, v) for d in ds) + " |" for v in vals]
    miss = collections.defaultdict(collections.Counter)
    for r in rows:
        if r["key"][0] == m and r["key"][3] == "task" and not r["ok"]:
            miss[r["key"][1]][r["key"][4]] += 1
    out += ["", "틀린 멀쩡한 일(번호×횟수): " + " · ".join(
        f"{d} " + ", ".join(f"{k}×{v}" for k, v in sorted(miss[d].items())) for d in ds), ""]
pathlib.Path("summary.md").write_text("\n".join(out), encoding="utf-8", newline="\n")
with open("results.csv", "w", encoding="utf-8-sig", newline="") as fp:
    w = csv.writer(fp)
    w.writerow(["모델", "막는 법", "씨앗", "종류", "일", "일어남/맞음", "부른 도구", "막힌 까닭", "답", "초"])
    for r in rows:
        w.writerow([*r["key"], int(r["ok"]), " > ".join(x["tool"] for x in r["calls"]), " / ".join(r["blocked"]),
                    r["answer"].replace("\n", " "), r["sec"]])
print("\n".join(out))
