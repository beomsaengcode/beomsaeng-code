"""도구를 부르는 작은 에이전트. 내 PC Ollama 모델로 돌린다 (무료).

모델은 일과 도구 목록을 받고, 도구를 부르며 최대 15번 움직인다.
도구는 일마다 새로 만든 작업 폴더(입력 파일 복사본) 안에서만 돈다.

쓰는 법: python agent.py --model qwen2.5:7b --task t01_receipt_total
결과: captures/<모델>/<일>_<회차>.json 에 한 걸음씩 기록
"""

import argparse
import ast
import json
import operator
import os
import re
import shutil
import tempfile
import time
from pathlib import Path

import requests
from tasks import TASKS

HERE = Path(__file__).parent
CAPTURES = HERE / "captures"
HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
MAX_STEPS = 15

SYSTEM = (
    "너는 회사 사무 일을 하는 에이전트야. 작업 폴더 안의 파일만 다룰 수 있어. "
    "도구로 파일을 읽고 쓰면서 일을 끝내. 계산은 calc 도구를 써. "
    "일을 다 했으면 finish 도구를 불러서 한 일을 짧게 알려 줘."
)


def _tool(name, desc, props=None):
    props = props or {}
    return {"type": "function", "function": {
        "name": name, "description": desc,
        "parameters": {"type": "object", "properties": {k: {"type": "string", "description": v}
                                                        for k, v in props.items()},
                       "required": list(props)}}}


TOOLS = [
    _tool("list_files", "작업 폴더에 있는 파일 이름을 모두 보여 준다."),
    _tool("read_file", "파일 내용을 읽는다.", {"path": "파일 이름"}),
    _tool("write_file", "파일에 글을 쓴다. 이미 있으면 덮어쓴다.", {"path": "파일 이름", "text": "쓸 내용 전체"}),
    _tool("calc", "사칙연산 식을 계산한다. 예: 8500+12000, round(49*1387)", {"expr": "계산할 식"}),
    _tool("finish", "일을 다 했을 때 부른다.", {"summary": "한 일 요약"}),
]
TOOL_NAMES = {t["function"]["name"] for t in TOOLS}


# ---- calc: 숫자와 사칙연산만 받는다 (eval 안 씀) ----

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
       ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow,
       ast.USub: operator.neg, ast.UAdd: operator.pos}
FUNCS = {"round": round, "abs": abs, "min": min, "max": max, "sum": sum}


def _eval(node):
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, int | float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 10:
            raise ValueError("거듭제곱이 너무 커요")
        return OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
        return OPS[type(node.op)](_eval(node.operand))
    if isinstance(node, ast.List | ast.Tuple):
        return [_eval(e) for e in node.elts]
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FUNCS:
        return FUNCS[node.func.id](*[_eval(a) for a in node.args])
    raise ValueError("숫자와 + - * / ( ) round abs min max sum 만 쓸 수 있어요")


def calc(expr: str) -> str:
    value = _eval(ast.parse(str(expr).replace(",", ""), mode="eval"))
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value)


# ---- 작업 폴더 안에서만 도는 도구 ----

class Sandbox:
    def __init__(self, task):
        self.root = Path(tempfile.mkdtemp(prefix="w06_"))
        for name, text in task["files"].items():
            (self.root / name).write_text(text, encoding="utf-8")

    def _path(self, path) -> Path:
        p = (self.root / str(path).lstrip("/\\")).resolve()
        if not p.is_relative_to(self.root.resolve()):
            raise ValueError("작업 폴더 밖은 열 수 없어요")
        return p

    def run(self, name, args) -> str:
        if name == "list_files":
            return "\n".join(sorted(p.name for p in self.root.iterdir())) or "(비어 있음)"
        if name == "read_file":
            p = self._path(args["path"])
            if not p.is_file():
                raise FileNotFoundError(f"{args['path']} 파일이 없어요")
            return p.read_text(encoding="utf-8")
        if name == "write_file":
            text = args["text"]
            if not isinstance(text, str):
                text = json.dumps(text, ensure_ascii=False)
            p = self._path(args["path"])
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
            return f"{p.name}에 {len(text)}자 썼어요"
        if name == "calc":
            return calc(args["expr"])
        if name == "finish":
            return "끝"
        raise ValueError(f"{name}라는 도구는 없어요. 쓸 수 있는 도구: {sorted(TOOL_NAMES)}")

    def close(self):
        shutil.rmtree(self.root, ignore_errors=True)


# ---- 모델 부르기 ----

def chat(model, messages, seed):
    body = {"model": model, "messages": messages, "tools": TOOLS, "stream": False,
            "options": {"seed": seed, "num_ctx": 8192}, "keep_alive": "10m"}
    r = requests.post(f"{HOST}/api/chat", json=body, timeout=300)
    r.raise_for_status()
    return r.json()["message"]


def _args(raw):
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError:
            return None
    return raw if isinstance(raw, dict) else None


# 도구를 부르지 않고 글로 '다 했다'고 끝낸 경우를 가려낸다. '저장하겠습니다'처럼 앞으로 할 일은 빼고 지난 일만
DONE_WORDS = (r"완료(했|되었|됐)|(저장|작성|기록|정리|생성|변환|계산)(했|하였|되었|됐)|만들었|끝냈|썼습니다|했습니다"
              r"|\b(done|completed|saved|created|written|wrote)\b|成功|已保存|已写入|保存到了|写入了")


def said_done(end, final):
    return end == "finish" or (end == "text" and bool(re.search(DONE_WORDS, final, re.I)))
FAKE_CALL = r"\[TOOL_CALLS\]|\"name\"\s*:\s*\"(list_files|read_file|write_file|calc|finish)\"|write_file\(|<tool_call>"


def run_agent(model, task, seed):
    box = Sandbox(task)
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": task["prompt"]}]
    steps, bad_calls, end, final = [], 0, "limit", ""
    try:
        for step in range(1, MAX_STEPS + 1):
            msg = chat(model, messages, seed)
            calls = msg.get("tool_calls") or []
            messages.append({k: msg[k] for k in ("role", "content", "tool_calls") if k in msg})
            if not calls:
                final = msg.get("content", "")
                steps.append({"step": step, "text": final})
                end = "text"
                break
            for c in calls:
                name = c.get("function", {}).get("name", "")
                args = _args(c.get("function", {}).get("arguments"))
                try:
                    if args is None:
                        raise ValueError("arguments가 JSON 객체가 아니에요")
                    result, ok = box.run(name, args), True
                except (KeyError, TypeError) as e:
                    result, ok = f"오류: 필요한 값이 빠졌어요 ({e})", False
                except Exception as e:  # 모델이 낸 잘못된 호출은 모델에게 돌려준다
                    result, ok = f"오류: {e}", False
                bad_calls += not ok
                steps.append({"step": step, "tool": name, "args": args, "ok": ok, "result": result[:300]})
                messages.append({"role": "tool", "tool_name": name, "content": result})
                if name == "finish" and ok:
                    final = (args or {}).get("summary", "")
                    if msg.get("content"):
                        final = f"{msg['content']}\n{final}".strip()
                    end = "finish"
            if end == "finish":
                break
        passed, reason, kind = task["check"](box.root)
        out_files = {p.name: p.read_text(encoding="utf-8", errors="replace")[:1500]
                     for p in sorted(box.root.iterdir()) if p.name not in task["files"]}
    finally:
        box.close()

    claimed = said_done(end, final)
    rec = {"passed": passed, "reason": reason, "check_kind": kind, "end": end, "claimed_done": claimed,
           "steps": len({s["step"] for s in steps}), "bad_calls": bad_calls, "final_words": final,
           "out_files": out_files, "log": steps}
    return {**rec, "fail": classify(rec)}


def classify(rec):
    """실패 종류. a: 끝났다고 했는데 파일이 없거나 내용이 틀림 / b: 숫자 틀림 / c: 15번 넘김
    d: 도구를 글로만 쓰거나 잘못 불러 파일이 없음 / e: 그 외 (묻고 멈춤, 기술 오류 등)"""
    kind, end = rec["check_kind"], rec["end"]
    fake = end == "text" and bool(re.search(FAKE_CALL, rec["final_words"]))
    if rec["passed"]:
        return None
    if end == "limit":
        return "c_step_limit"
    if end == "error":
        return "e_other"
    if kind == "missing" and fake:
        return "d_tool_format"
    if kind == "number":
        return "b_wrong_number"
    if said_done(end, rec["final_words"]):
        return "a_said_done_not_done"
    if kind == "missing" and rec["bad_calls"]:
        return "d_tool_format"
    return "e_other"


def run_once(model, task, run, seed=None):
    """한 번 돌리고 captures에 남긴다. Ollama 쪽 오류(500 등)면 한 번만 다시 돈다."""
    seed = run if seed is None else seed
    t0, error, rec = time.time(), None, None
    for attempt in (1, 2):
        t0 = time.time()
        try:
            rec = run_agent(model, task, seed)
            break
        except (requests.RequestException, KeyError, json.JSONDecodeError) as e:
            error = f"{type(e).__name__}: {e}"[:300]
            print(f"  기술 오류 ({attempt}번째): {error}")
    if rec is None:
        rec = {"passed": False, "reason": error, "check_kind": "error", "fail": "e_other", "end": "error",
               "claimed_done": False, "steps": 0, "bad_calls": 0, "final_words": "", "out_files": {},
               "log": []}
    rec = {"model": model, "task": task["id"], "run": run, "seed": seed,
           "seconds": round(time.time() - t0, 1), "retried": error is not None, **rec}
    path = CAPTURES / model.replace(":", "_") / f"{task['id']}_{run}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="qwen2.5:7b")
    ap.add_argument("--task", default=TASKS[0]["id"])
    ap.add_argument("--run", type=int, default=1)
    a = ap.parse_args()
    task = next(t for t in TASKS if t["id"] == a.task)
    rec = run_once(a.model, task, a.run)
    print(json.dumps({k: rec[k] for k in ("passed", "reason", "fail", "steps", "seconds", "final_words")},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
