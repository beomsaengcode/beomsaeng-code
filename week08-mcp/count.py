"""줄 수 재기: 도구 하나를 붙일 때 어디에 몇 줄을 쓰나 → lines.csv

server.py · handwritten.py 안의 '# --- tool: 이름' ~ '# --- end' 덩이를 센다(빈 줄 빼고).
직접 연결은 도구 덩이 말고도 TOOLS 목록 한 줄 · CALL 표 한 줄이 더 든다.
클라이언트(mcp_client.py)에 도구 이름이 몇 번 나오는지도 센다.
"""

import csv
import re
from pathlib import Path

HERE = Path(__file__).parent
NAMES = ["find_employee", "leave_balance", "list_rooms", "book_room", "search_policy", "lunch_menu"]


def blocks(path: Path) -> dict[str, int]:
    text = path.read_text(encoding="utf-8")
    out = {}
    for name, body in re.findall(r"# --- tool: (\w+)\n(.*?)# --- end", text, re.DOTALL):
        out[name] = sum(1 for ln in body.splitlines() if ln.strip())
    return out


def mentions(path: Path, name: str) -> int:
    return len(re.findall(rf"\b{name}\b", path.read_text(encoding="utf-8")))


def main():
    srv, hand = blocks(HERE / "server.py"), blocks(HERE / "handwritten.py")
    client = HERE / "mcp_client.py"
    handfile = HERE / "handwritten.py"
    rows = []
    for n in NAMES:
        extra = mentions(handfile, n) - 2  # 덩이 안 함수 이름 1번 + 덩이 밖 표에 나온 줄 수
        rows.append({"tool": n, "mcp_server_lines": srv[n], "mcp_client_lines_changed": 0,
                     "mcp_client_name_mentions": mentions(client, n),
                     "direct_tool_block_lines": hand[n], "direct_extra_lines": 2, "direct_name_mentions_outside_block": extra})
    total = {k: sum(r[k] for r in rows) for k in rows[0] if k != "tool"}
    rows.append({"tool": "합계", **total})
    files = {p: sum(1 for ln in (HERE / p).read_text(encoding="utf-8").splitlines() if ln.strip())
             for p in ("server.py", "mcp_client.py", "handwritten.py", "company.py", "evil_server.py")}
    with open(HERE / "lines.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
        f.write("\n")
        f.write("file,nonblank_lines\n")
        for p, n in files.items():
            f.write(f"{p},{n}\n")
    for r in rows:
        print(r)
    print(files)


if __name__ == "__main__":
    main()
