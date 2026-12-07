"""채점용 작은 실행기. solve.py가 테스트 하나마다 새 파이썬(python -I)으로 이 파일을 띄운다.

python -I runner.py <코드 파일> <입력 JSON> <결과 JSON> <함수 이름>
함수 부르는 시간만 잰다 (파이썬 켜는 시간 · 입력 읽는 시간은 뺌). 결과는 JSON 파일로 남긴다.
"""

import json
import sys
import time


def main():
    code_path, in_path, out_path, func = sys.argv[1:5]
    out = {"ok": False}
    try:
        with open(code_path, encoding="utf-8") as f:
            src = f.read()
        ns = {"__name__": "solution"}  # if __name__ == "__main__": 아래는 돌지 않게
        exec(compile(src, "solution.py", "exec"), ns)
        fn = ns.get(func)
        if fn is None and "Solution" in ns:  # 리트코드처럼 class Solution 안에 넣어 온 경우
            fn = getattr(ns["Solution"](), func)
            out["class_wrapper"] = True
        with open(in_path, encoding="utf-8") as f:
            args = json.load(f)
        t0 = time.perf_counter()
        result = fn(*args)
        out["sec"] = time.perf_counter() - t0
        try:
            json.dumps(result)
            out.update(ok=True, result=result)
        except (TypeError, ValueError):
            out.update(ok=True, result=repr(result)[:200], not_json=type(result).__name__)
    except BaseException as e:  # 모델 코드가 무엇을 던져도 (SystemExit 포함) 기록만 한다
        tb = e.__traceback__
        line = None
        while tb is not None:
            if tb.tb_frame.f_code.co_filename == "solution.py":
                line = tb.tb_lineno
            tb = tb.tb_next
        out["error"] = f"{type(e).__name__}: {e}"[:300]
        out["line"] = line
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)


if __name__ == "__main__":
    main()
