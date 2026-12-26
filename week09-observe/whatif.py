"""줄이는 방법마다 얼마가 줄었을지 내 클로드 코드 기록으로 셈한다. 글 내용은 저장하지 않고 합계만 남긴다.

쓰는 법: python -X utf8 whatif.py [끝나는 시각 ISO, 기본 지금] → whatif.json
돈은 모두 'API로 냈다면'이다. 셈에 넣은 가정은 whatif.json의 "가정"에 같이 적는다.
"""

import json
import statistics as st
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cost import PRICE

DAYS, LIMIT, REST = 14, 200_000, 3600
SUMMARY = (5_000, 10_000)  # 압축 요약이 쓰는 출력 토큰 가정(적게, 많게)
CAP = 4_000  # 도구 결과를 이만큼만 받았다면(글자)


def text_len(c):
    if isinstance(c, str):
        return len(c)
    return sum(len(x.get("text") or "") for x in c if isinstance(x, dict)) if isinstance(c, list) else 0


def read_one(arg):
    path, s0, e0 = arg
    calls, compacts, names, results = {}, [], {}, []
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    for line in lines:
        try:
            d = json.loads(line)
        except ValueError:
            continue
        ts = d.get("timestamp") or ""
        if not s0 <= ts < e0:
            continue
        if d.get("subtype") == "compact_boundary":
            compacts.append(ts)
        m = d.get("message") or {}
        blocks = m.get("content") if isinstance(m.get("content"), list) else []
        for b in blocks:
            if isinstance(b, dict) and b.get("type") == "tool_use":
                names[b.get("id")] = b.get("name")
            if isinstance(b, dict) and b.get("type") == "tool_result":
                results.append((b.get("tool_use_id"), text_len(b.get("content"))))
        u = m.get("usage")
        if d.get("type") == "assistant" and u and m.get("model") in PRICE:
            c5 = (u.get("cache_creation") or {}).get("ephemeral_5m_input_tokens", 0)
            calls[m.get("id")] = (ts, m["model"], u.get("input_tokens") or 0, u.get("cache_creation_input_tokens") or 0,
                                  u.get("cache_read_input_tokens") or 0, u.get("output_tokens") or 0, c5)
    return sorted(calls.values()), compacts, [(i, names.get(i, "?"), n) for i, n in results]


def write_usd(c):
    p = PRICE[c[1]]
    return (c[6] * p[1] + (c[3] - c[6]) * p[2]) / 1e6


def usd(c):
    p = PRICE[c[1]]
    return write_usd(c) + (c[2] * p[0] + c[4] * p[3] + c[5] * p[4]) / 1e6


def early_compact(sessions, after, wrote, out):
    """대화가 LIMIT을 넘을 때마다 압축했다면: (줄어든 읽기 값, 새로 든 압축 값, 압축 횟수)"""
    saved = paid = n = 0
    for calls in sessions:
        off = 0
        for c in calls:
            ctx = c[2] + c[3] + c[4]
            if off and ctx - off < after:
                off = max(0, ctx - after)
            sim, p = ctx - off, PRICE[c[1]]
            if sim > LIMIT:
                paid += (wrote * p[2] + out * p[4] + sim * p[3]) / 1e6
                off, sim, n = off + sim - after, after, n + 1
            saved += min(ctx - sim, c[4]) * p[3] / 1e6
    return saved, paid, n


def main():
    end = datetime.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else datetime.now(timezone.utc)
    end = end.astimezone(timezone.utc)
    start = end - timedelta(days=DAYS)
    s0, e0 = (x.strftime("%Y-%m-%dT%H:%M:%S") for x in (start, end))
    files = [p for p in (Path.home() / ".claude" / "projects").rglob("*.jsonl") if p.stat().st_mtime > start.timestamp()]
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(read_one, [(str(p), s0, e0) for p in files], chunksize=8))
    seen, seen_c, seen_r, sessions, tools = set(), set(), set(), [], []
    total = Counter()
    after, wrote, real_paid, first, rests = [], [], 0, [], []
    for calls, compacts, results in res:
        calls = [c for c in calls if c not in seen]
        seen.update(calls)
        tools += [(n, k) for i, n, k in results if i not in seen_r]
        seen_r.update(i for i, _, _ in results)
        marks = [t for t in compacts if t not in seen_c]
        seen_c.update(marks)
        if not calls:
            continue
        sessions.append(calls)
        first.append(calls[0])
        special = {calls[0]}
        for t in marks:
            c = next((c for c in calls if c[0] > t), None)
            if c and c not in special:
                special.add(c)
                after.append(c[2] + c[3] + c[4])
                wrote.append(c[3])
                real_paid += write_usd(c)
                total["압축 뒤 다시 쓰기"] += write_usd(c)
        total["대화 첫머리"] += write_usd(calls[0])
        t = [datetime.fromisoformat(c[0].replace("Z", "+00:00")) for c in calls]
        for a, b, c in zip(t, t[1:], calls[1:], strict=False):
            if (b - a).total_seconds() > REST and c[3] > 50_000 and c not in special:
                special.add(c)
                rests.append(c)
                total["1시간 넘게 쉰 뒤 다시 쓰기"] += write_usd(c)
        total["일하면서 새로 들어온 글"] += sum(write_usd(c) for c in calls if c not in special)
        total["모두"] += sum(map(usd, calls))
    a, w = st.median(after), st.median(wrote)
    runs = [early_compact(sessions, a, w, o) for o in SUMMARY]
    rest_usd = sum(map(write_usd, rests))
    fw = st.median(c[3] for c in first)
    alt = [sum(k * PRICE[c[1]][2] + o * PRICE[c[1]][4] for c in rests) / 1e6 for k, o in ((fw, 2_000), (w, 10_000))]
    chars = sum(n for _, n in tools)
    cmd = [n for k, n in tools if k in ("Bash", "PowerShell")]
    out = {
        "기간": [s0, e0], "모두($)": total["모두"],
        "캐시 쓰기 나눔($)": {k: round(v, 1) for k, v in total.items() if k != "모두"},
        "20만에서 압축": {"횟수": runs[0][2], "실제 압축 횟수": len(after), "줄어든 읽기($)": runs[0][0], "새 압축 값($)": [r[1] for r in runs],
                     "실제 압축이 쓴 값($)": real_paid, "남는 돈($) 실제 압축이 그대로라면": [r[0] - r[1] for r in runs],
                     "남는 돈($) 실제 압축이 모두 없어진다면": [r[0] - r[1] + real_paid for r in runs]},
        "1시간 넘게 쉬고 이은 것": {"번": len(rests), "값($)": rest_usd, "한 번에($)": rest_usd / len(rests), "새 대화로 시작했다면($)": alt[0], "압축해 두고 이었다면($)": alt[1]},
        "도구 결과": {"개수": len(tools), "글자": chars, "명령 실행 몫": sum(cmd) / chars, f"{CAP}자 넘는 결과 개수 몫": sum(n > CAP for _, n in tools) / len(tools),
                  f"{CAP}자 넘는 결과의 글자 몫": sum(n for _, n in tools if n > CAP) / chars, f"{CAP}자에서 잘랐다면 줄어든 글자 몫": sum(max(0, n - CAP) for _, n in tools) / chars},
        "가정": {"압축 뒤 대화 크기(중앙값)": a, "압축 뒤 새로 쓴 토큰(중앙값)": w, "요약 출력": SUMMARY, "새 대화 첫머리(중앙값)": fw, "인계 글": 2_000},
    }
    Path(__file__).with_name("whatif.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
