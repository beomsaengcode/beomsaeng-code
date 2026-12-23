"""측정을 다시 돌리지 않고 captures/traces.json의 답 · 도구 기록으로 다시 채점해 results.csv의 ok만 고쳐 쓴다.

python rescore.py   (tasks.py check를 고친 뒤)
"""

import csv
import json

from tasks import TASKS

CHECK = {tid: check for tid, _, _, check in TASKS}


def main():
    with open("captures/traces.json", encoding="utf-8") as f:
        traces = json.load(f)["traces"]
    with open("results.csv", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    changed = []
    for r in rows:
        t = traces[f"{r['cond']}/{r['task']}"]
        ok = str(int(CHECK[r["task"]](t["answer"], t["calls"])))
        if ok != r["ok"]:
            changed.append(f"{r['cond']}/{r['task']} {r['ok']}->{ok}")
            r["ok"] = ok
    with open("results.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("바뀐 칸:", ", ".join(changed) or "없음")
    for cond in dict.fromkeys(r["cond"] for r in rows):
        rs = [r for r in rows if r["cond"] == cond]
        print(cond, rs[0]["model"], "ok", sum(int(r["ok"]) for r in rs), "/", len(rs))


if __name__ == "__main__":
    main()
