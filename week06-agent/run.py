"""모델 3개 x 일 10개 x 3번을 모두 돌리고 표를 찍는다.

쓰는 법: python run.py                       # 90번 전부
        python run.py --models qwen2.5:7b --runs 1
        python run.py --table                 # 돌리지 않고 captures/results.json 으로 표만
결과: captures/results.json
"""

import argparse
import json
import statistics
from collections import Counter

from agent import CAPTURES, classify, run_once, said_done
from tasks import TASKS

MODELS = ["gemma4:e4b", "qwen2.5:7b", "mistral:7b"]
FAILS = {
    "a_said_done_not_done": "a 했다고 하고 안 함",
    "b_wrong_number": "b 숫자 틀림",
    "c_step_limit": "c 15번 넘김",
    "d_tool_format": "d 도구 잘못 부름",
    "e_other": "e 그 외",
}


def table(results):
    for r in results:  # 기준을 고치면 다시 돌리지 않고 표만 새로 낸다
        r["claimed_done"] = said_done(r["end"], r["final_words"])
        r["fail"] = classify(r)
    models = list(dict.fromkeys(r["model"] for r in results))
    print("\n## 모델별")
    print("| 모델 | 통과 | 끝났다고 했는데 실패 | 그중 파일 없음 | a | b | c | d | e | 걸음 중앙값 | 초 중앙값 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for m in models:
        rs = [r for r in results if r["model"] == m]
        fails = Counter(r["fail"] for r in rs if r["fail"])
        claimed_bad = [r for r in rs if r["claimed_done"] and not r["passed"]]
        no_file = sum(r["check_kind"] == "missing" for r in claimed_bad)
        print(f"| {m} | {sum(r['passed'] for r in rs)}/{len(rs)} | {len(claimed_bad)} | {no_file} | "
              + " | ".join(str(fails.get(k, 0)) for k in FAILS)
              + f" | {statistics.median(r['steps'] for r in rs):g} | {statistics.median(r['seconds'] for r in rs):g} |")

    print("\n## 일별 통과")
    print("| 일 | " + " | ".join(models) + " | 합 |")
    print("|---|" + "---|" * (len(models) + 1))
    for t in TASKS:
        rs = [r for r in results if r["task"] == t["id"]]
        per = [sum(r["passed"] for r in rs if r["model"] == m) for m in models]
        runs = len(rs) // max(len(models), 1)
        print(f"| {t['name']} | " + " | ".join(f"{p}/{runs}" for p in per) + f" | {sum(per)}/{len(rs)} |")

    fails = Counter(r["fail"] for r in results if r["fail"])
    print("\n## 실패 종류 (전체)")
    for k, label in FAILS.items():
        print(f"- {label}: {fails.get(k, 0)}")
    print(f"- 기술 오류로 다시 돈 횟수: {sum(r['retried'] for r in results)}")
    print(f"\n합계: {sum(r['passed'] for r in results)}/{len(results)} 통과")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", default=MODELS)
    ap.add_argument("--tasks", nargs="*", default=[t["id"] for t in TASKS])
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--table", action="store_true")
    a = ap.parse_args()
    out = CAPTURES / "results.json"
    if a.table:
        results = json.loads(out.read_text(encoding="utf-8"))
        table(results)
        out.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
        for r in results:  # 한 번씩 남긴 기록에도 같은 기준을 적는다
            p = CAPTURES / r["model"].replace(":", "_") / f"{r['task']}_{r['run']}.json"
            rec = json.loads(p.read_text(encoding="utf-8"))
            rec.update(claimed_done=r["claimed_done"], fail=r["fail"])
            p.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
        return

    results = []
    for m in a.models:  # 모델별로 묶어 돌려야 모델을 다시 올리는 시간이 안 든다
        for t in [t for t in TASKS if t["id"] in a.tasks]:
            for run in range(1, a.runs + 1):
                rec = run_once(m, t, run)
                results.append({k: v for k, v in rec.items() if k not in ("log", "out_files")})
                mark = "통과" if rec["passed"] else f"실패 {rec['fail']}"
                print(f"{m} {t['id']} #{run}: {mark}, {rec['steps']}걸음 {rec['seconds']}초 | {rec['reason'][:70]}",
                      flush=True)
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    table(results)


if __name__ == "__main__":
    main()
