"""모델 3개 x 문제 10개 x 3번을 모두 돌리고 표를 찍는다.

쓰는 법: python run.py                       # 90번 전부 (모델은 깔린 것 중 PREFER 순서로 3개)
        python run.py --models qwen2.5:7b --runs 1
        python run.py --table                 # 돌리지 않고 captures/results.json 으로 표만
결과: captures/results.json
"""

import argparse
import json
import statistics
from collections import Counter

import requests
from solve import CAPTURES, FAILS, HOST, run_once
from tasks import TASKS

PREFER = ["qwen2.5-coder:7b", "gemma4:e4b", "qwen2.5:7b", "mistral:7b"]  # 코딩 모델이 있으면 먼저
LEVELS = ["쉬움", "보통", "어려움"]


def installed_models():
    names = {m["name"] for m in requests.get(f"{HOST}/api/tags", timeout=10).json()["models"]}
    return [m for m in PREFER if m in names][:3]


def _med(xs):
    xs = [x for x in xs if x is not None]
    return f"{statistics.median(xs):g}" if xs else "-"


def table(results):
    models = list(dict.fromkeys(r["model"] for r in results))
    runs = sorted({r["run"] for r in results})

    print("\n## 모델별 (다 맞힘 = 숨은 테스트 전부 통과)")
    print("| 모델 | 회차별 다 맞힘 /10 | 합 | 쉬움 | 보통 | 어려움 | 3번 다 맞힌 문제 | 테스트 통과 | 답 시간 중앙값 | 답 토큰 중앙값 |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for m in models:
        rs = [r for r in results if r["model"] == m]
        per_run = [sum(r["passed"] for r in rs if r["run"] == k) for k in runs]
        lv = []
        for level in LEVELS:
            x = [r for r in rs if r["level"] == level]
            lv.append(f"{sum(r['passed'] for r in x)}/{len(x)}")
        always = sum(all(r["passed"] for r in rs if r["task"] == t["id"]) for t in TASKS)
        tp, tt = sum(r.get("n_pass", 0) for r in rs), sum(r.get("n_total", 0) for r in rs)
        print(f"| {m} | {' · '.join(map(str, per_run))} | {sum(r['passed'] for r in rs)}/{len(rs)} | "
              + " | ".join(lv) + f" | {always}/10 | {tp}/{tt} | {_med(r['llm_sec'] for r in rs)}초 | "
              f"{_med(r['tokens_out'] for r in rs)} |")

    print("\n## 실패 종류 (한 번 푼 것마다 처음 떨어진 테스트 기준)")
    print("| 모델 | " + " | ".join(FAILS.values()) + " | 예는 맞혔는데 숨은 테스트에서 떨어짐 | 통과한 줄 알았는데 큰 입력에서 시간 초과 |")
    print("|---|" + "---|" * (len(FAILS) + 2))
    for m in [*models, "합"]:
        rs = [r for r in results if m in ("합", r["model"])]
        c = Counter(r["fail"] for r in rs if r["fail"])
        hidden = sum(r.get("sample_ok", False) and not r["passed"] for r in rs)
        print(f"| {m} | " + " | ".join(str(c.get(k, 0)) for k in FAILS)
              + f" | {hidden} | {sum(r.get('big_tle_only', False) for r in rs)} |")

    print("\n## 문제별 다 맞힘")
    print("| 문제 | 난이도 | " + " | ".join(models) + " | 합 |")
    print("|---|---|" + "---|" * (len(models) + 1))
    for t in TASKS:
        rs = [r for r in results if r["task"] == t["id"]]
        per = [sum(r["passed"] for r in rs if r["model"] == m) for m in models]
        n = len(rs) // max(len(models), 1)
        print(f"| {t['id']} {t['name']} | {t['level']} | " + " | ".join(f"{p}/{n}" for p in per)
              + f" | {sum(per)}/{len(rs)} |")

    print("\n## 가장 많이 떨어진 테스트 (모든 시도)")
    c = Counter((r["task"], x["note"], x["verdict"]) for r in results for x in r["tests"] if x["verdict"] != "pass")
    for (task, note, verdict), k in c.most_common(10):
        print(f"- {task} '{note}' {FAILS[verdict]}: {k}번")

    print("\n## 흥미로운 사례: 예는 다 맞혔는데 큰 입력이 아닌 숨은 테스트 하나에서만 떨어짐")
    near = [r for r in results if r.get("sample_ok") and not r["passed"]
            and sum(x["verdict"] != "pass" for x in r["tests"]) == 1
            and next(x for x in r["tests"] if x["verdict"] != "pass")["kind"] == "edge"]
    for r in near[:8]:
        print(f"- {r['model']} {r['task']} #{r['run']}: {r['n_pass']}/{r['n_total']} | {r['fail_detail'][:140]}")
    if not near:
        print("- 없음")

    print(f"\n합계: {sum(r['passed'] for r in results)}/{len(results)} 다 맞힘, "
          f"기술 오류로 다시 돈 횟수 {sum(r['retried'] for r in results)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*")
    ap.add_argument("--tasks", nargs="*", default=[t["id"] for t in TASKS])
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--table", action="store_true")
    a = ap.parse_args()
    out = CAPTURES / "results.json"
    if a.table:
        table(json.loads(out.read_text(encoding="utf-8")))
        return

    models = a.models or installed_models()
    print("모델:", ", ".join(models), flush=True)
    results = []
    for m in models:  # 모델별로 묶어 돌려야 모델을 다시 올리는 시간이 안 든다
        for t in [t for t in TASKS if t["id"] in a.tasks]:
            for run in range(1, a.runs + 1):
                rec = run_once(m, t, run)
                results.append(rec)
                mark = "다 맞힘" if rec["passed"] else f"{FAILS[rec['fail']]} | {rec['fail_detail'][:80]}"
                print(f"{m} {t['id']} #{run}: {rec.get('n_pass', 0)}/{rec.get('n_total', '-')} {mark} "
                      f"| 답 {rec['llm_sec']}초", flush=True)
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    table(results)


if __name__ == "__main__":
    main()
