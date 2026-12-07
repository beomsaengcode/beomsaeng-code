"""모델에게 문제 하나를 주고, 받은 함수를 숨은 테스트로 채점한다. 내 PC Ollama 모델로 돈다 (무료).

테스트 하나마다 새 파이썬(python -I runner.py)을 띄워 따로 돌리고, 2초를 넘기면 시간 초과로 본다.

쓰는 법: python solve.py --model qwen2.5:7b --task e1_compress          # 한 번 풀게 하고 채점
        python solve.py --reference                                   # 정답 풀이가 시간 안에 다 통과하는지
        python solve.py --code my.py --task h2_rooms                  # 내가 쓴 코드 채점
결과: captures/<모델>/<문제>_<회차>.json (모델이 낸 글 그대로 + 추린 코드 + 테스트마다 결과)
"""

import argparse
import ast
import atexit
import inspect
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import requests
from tasks import LIMIT_SEC, REF, TASKS, tests_of

HERE = Path(__file__).parent
CAPTURES = HERE / "captures"
RUNNER = HERE / "runner.py"
HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
KILL_SEC = LIMIT_SEC + 3  # 파이썬 켜기 · 큰 입력 읽기 몫. 함수 시간은 runner가 따로 재서 2초와 비교한다

SYSTEM = (
    "너는 코딩테스트를 푸는 개발자야. 문제를 읽고 파이썬 함수 하나를 ```python 코드 블록 하나에 담아 답해. "
    "표준 라이브러리만 쓸 수 있어. 입력을 읽거나 출력하지 말고, 주어진 함수 모양 그대로 써."
)
FAILS = {
    "wrong_answer": "틀린 답",
    "time_limit": "시간 초과",
    "runtime_error": "실행 오류",
    "no_code": "코드 없음",
    "syntax_error": "문법 오류",
}

_WORK = Path(tempfile.mkdtemp(prefix="week07_"))
atexit.register(shutil.rmtree, _WORK, True)


def prompt_of(task):
    return (f"# {task['name']}\n\n{task['statement']}\n\n시간 제한: 테스트 하나에 {LIMIT_SEC:g}초 (파이썬)\n\n"
            f"함수 모양:\n```python\n{task['signature']}\n```")


def chat(model, task, seed):
    body = {"model": model, "stream": False, "keep_alive": "10m",
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt_of(task)}],
            "options": {"seed": seed, "num_ctx": 8192, "num_predict": 7680}}
    r = requests.post(f"{HOST}/api/chat", json=body, timeout=600)
    r.raise_for_status()
    return r.json()


def extract_code(text, func):
    """코드 블록 중 문제 함수를 정의한 마지막 블록. 블록이 없으면 'def 함수'부터 끝까지."""
    blocks = re.findall(r"```[^\n]*\n(.*?)(?:```|\Z)", text, re.S)
    hit = [b for b in blocks if re.search(rf"def\s+{func}\s*\(", b)]
    if hit:
        return hit[-1], "block"
    m = re.search(rf"^[ \t]*def\s+{func}\s*\(", text, re.M)
    if m:
        return text[m.start():], "no_fence"
    return None, "none"


def _same(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b, strict=True))
    return a == b


def _short(v, n=120):
    s = repr(v)
    return s if len(s) <= n else s[:n] + f"... (길이 {len(s)})"


def _input_file(task_id, i, case):
    p = _WORK / "in" / f"{task_id}_{i}.json"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(case["args"], ensure_ascii=False), encoding="utf-8")
    return p


def run_test(code_path, task, i, case):
    """테스트 하나: (판정, 함수 시간, 자세한 내용)."""
    out = _WORK / f"out_{os.getpid()}.json"
    out.unlink(missing_ok=True)
    cmd = [sys.executable, "-I", str(RUNNER), str(code_path), str(_input_file(task["id"], i, case)), str(out), task["func"]]
    try:
        p = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                           timeout=KILL_SEC, cwd=_WORK)
    except subprocess.TimeoutExpired:
        return "time_limit", None, f"{KILL_SEC:g}초 넘어 강제 종료"
    if not out.exists():
        err = p.stderr.decode("utf-8", "replace").strip().splitlines()
        return "runtime_error", None, f"프로세스가 죽음 (코드 {p.returncode}) {err[-1] if err else ''}"[:200]
    res = json.loads(out.read_text(encoding="utf-8"))
    if not res["ok"]:
        return "runtime_error", None, f"{res['error']} (줄 {res.get('line')})"
    sec = round(res["sec"], 3)
    if res["sec"] > LIMIT_SEC:
        return "time_limit", sec, f"함수가 {sec}초 걸림"
    if res.get("not_json") or not _same(res["result"], case["expected"]):
        return "wrong_answer", sec, f"정답 {_short(case['expected'])}, 낸 답 {_short(res['result'])}"
    return "pass", sec, ""


def grade(code, task):
    """코드 하나를 숨은 테스트 전부로 채점한다."""
    rec = {"code_chars": len(code or "")}
    if code is None:
        return {**rec, "passed": False, "fail": "no_code", "fail_detail": "코드 블록에 문제 함수가 없음", "tests": []}
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return {**rec, "passed": False, "fail": "syntax_error", "fail_detail": f"{e.msg} (줄 {e.lineno})", "tests": []}
    if not any(isinstance(n, ast.FunctionDef) and n.name == task["func"] for n in ast.walk(tree)):
        return {**rec, "passed": False, "fail": "no_code", "fail_detail": "함수 이름이 다름", "tests": []}
    code_path = _WORK / f"solution_{os.getpid()}.py"
    code_path.write_text(code, encoding="utf-8")
    tests = []
    for i, case in enumerate(tests_of(task["id"])):
        verdict, sec, detail = run_test(code_path, task, i, case)
        tests.append({"i": i, "kind": case["kind"], "note": case["note"], "verdict": verdict, "sec": sec,
                      "detail": detail})
    bad = [t for t in tests if t["verdict"] != "pass"]
    rec.update(passed=not bad, n_pass=len(tests) - len(bad), n_total=len(tests), tests=tests,
               fail=bad[0]["verdict"] if bad else None,
               fail_detail=f"{bad[0]['note']}: {bad[0]['detail']}" if bad else "",
               sample_ok=all(t["verdict"] == "pass" for t in tests if t["kind"] == "sample"),
               # 예 · 경계는 다 맞혔는데 큰 입력에서만 시간 초과
               big_tle_only=bool(bad) and all(t["kind"] == "big" for t in bad)
               and any(t["verdict"] == "time_limit" for t in bad))
    return rec


def run_once(model, task, run, seed=None):
    """한 번 풀게 하고 채점해서 captures에 남긴다. Ollama 쪽 오류(500 등)면 한 번만 다시 돈다."""
    seed = run if seed is None else seed
    resp, error = None, None
    for attempt in (1, 2):
        t0 = time.time()
        try:
            resp = chat(model, task, seed)
            break
        except (requests.RequestException, KeyError, json.JSONDecodeError) as e:
            error = f"{type(e).__name__}: {e}"[:300]
            print(f"  기술 오류 ({attempt}번째): {error}")
    llm_sec = round(time.time() - t0, 1)
    msg = (resp or {}).get("message", {})
    text = msg.get("content", "")
    code, how = extract_code(text, task["func"])
    t1 = time.time()
    graded = grade(code, task)
    if resp is None:
        graded.update(fail="no_code", fail_detail=f"Ollama 오류: {error}")
    rec = {"model": model, "task": task["id"], "level": task["level"], "run": run, "seed": seed,
           "llm_sec": llm_sec, "test_sec": round(time.time() - t1, 1),
           "tokens_in": (resp or {}).get("prompt_eval_count"), "tokens_out": (resp or {}).get("eval_count"),
           "done_reason": (resp or {}).get("done_reason"), "retried": error is not None, "code_from": how,
           **graded}
    path = CAPTURES / model.replace(":", "_") / f"{task['id']}_{run}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    full = {**rec, "prompt": {"system": SYSTEM, "user": prompt_of(task)}, "raw_output": text,
            "thinking": msg.get("thinking"), "code": code}
    path.write_text(json.dumps(full, ensure_ascii=False, indent=1), encoding="utf-8")
    return rec


def _line(rec):
    if rec["passed"]:
        mark = f"통과 {rec['n_pass']}/{rec['n_total']}"
    else:
        mark = f"실패 {FAILS[rec['fail']]} {rec.get('n_pass', 0)}/{rec.get('n_total', '-')} | {rec['fail_detail']}"
    return mark[:150]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--task", help="문제 id (예: e1_compress)")
    ap.add_argument("--run", type=int, default=1)
    ap.add_argument("--reference", action="store_true", help="정답 풀이를 같은 채점기로")
    ap.add_argument("--code", help="채점할 내 코드 파일")
    a = ap.parse_args()
    tasks = [t for t in TASKS if a.task in (None, t["id"])]
    if a.reference or a.code:
        for t in tasks:
            code = Path(a.code).read_text(encoding="utf-8") if a.code else inspect.getsource(REF[t["func"]])
            rec = grade(code, t)
            slowest = max((x["sec"] or 0 for x in rec["tests"]), default=0)
            print(f"{t['id']}: {_line(rec)}, 가장 느린 테스트 {slowest}초")
        return
    if not (a.model and a.task):
        ap.error("--model 과 --task 가 필요해요 (또는 --reference)")
    rec = run_once(a.model, tasks[0], a.run)
    print(f"{a.model} {a.task} #{a.run}: {_line(rec)} | 모델 {rec['llm_sec']}초, 채점 {rec['test_sec']}초")


if __name__ == "__main__":
    main()
