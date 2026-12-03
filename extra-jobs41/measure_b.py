"""B. FastAPI 서버에 질문 10개를 보내 답 시간을 잰다(서버는 먼저 띄워 둠). 실행: python measure_b.py http://localhost:8765"""

import json
import sys
import time
from pathlib import Path

import requests

URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
QS = json.loads((Path(__file__).parent.parent / "week02-rag/questions.json").read_text(encoding="utf-8"))
rows = []
for q in QS:
    t = time.time()
    a = requests.post(f"{URL}/ask", json={"q": q["q"]}, timeout=300).json()["answer"]
    rows.append({"q": q["q"], "sec": round(time.time() - t, 2), "ok": all(k in a for k in q["keys"])})
    print(rows[-1]["sec"], rows[-1]["ok"], q["q"])
secs = sorted(r["sec"] for r in rows)
print("맞음", sum(r["ok"] for r in rows), "/ 10 · 첫 답", rows[0]["sec"], "초 · 가운데", secs[len(secs) // 2], "초")
(Path(__file__).parent / "b_result.json").write_text(json.dumps({"url": URL, "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
