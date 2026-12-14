"""draws.json에 새 회차 하나를 검증해서 추가한다.

사용: python scripts/add_draw.py --round 1255 --numbers "3 11 19 27 35 44" --bonus 8 [--date 2026-12-19] [--file draws.json]

- 회차는 마지막 회차 + 1이어야 한다(이미 있으면 같은 값일 때만 통과, 다르면 실패).
- 날짜를 생략하면 마지막 추첨일 + 7일(토요일)로 정한다.
- 번호 6개는 1~45 안의 서로 다른 수, 보너스는 1~45이며 번호 6개와 겹치지 않아야 한다.
"""
import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path


class DrawError(ValueError):
    pass


def parse_numbers(text):
    parts = [p for p in re.split(r"[\s,]+", text.strip()) if p]
    if len(parts) != 6 or not all(p.isdigit() for p in parts):
        raise DrawError(f"번호는 6개의 숫자여야 해요: {text!r}")
    nums = sorted(int(p) for p in parts)
    if len(set(nums)) != 6 or not all(1 <= n <= 45 for n in nums):
        raise DrawError(f"번호는 1~45의 서로 다른 수 6개여야 해요: {nums}")
    return nums


def render(data):
    lines = [json.dumps(d, ensure_ascii=False, separators=(",", ":")) for d in data["draws"]]
    head = '{"updatedAt": ' + json.dumps(data["updatedAt"]) + ', "draws": [\n'
    return head + ",\n".join("  " + line for line in lines) + "\n]}\n"


def add_draw(data, round_no, numbers, bonus, date=None, today=None):
    """data를 바꾸고 True(추가됨) 또는 False(이미 같은 값이 있음)를 돌려준다."""
    if not 1 <= bonus <= 45 or bonus in numbers:
        raise DrawError(f"보너스 번호는 1~45이고 번호 6개와 겹치면 안 돼요: {bonus}")
    draws = data["draws"]
    last = draws[-1]
    new_date = date or (dt.date.fromisoformat(last["date"]) + dt.timedelta(days=7)).isoformat()
    entry = {"round": round_no, "date": new_date, "numbers": numbers, "bonus": bonus}

    existing = next((d for d in draws if d["round"] == round_no), None)
    if existing is not None:
        if existing["numbers"] == numbers and existing["bonus"] == bonus:
            return False
        raise DrawError(f"{round_no}회는 이미 다른 번호로 들어 있어요: {existing}")
    if round_no != last["round"] + 1:
        raise DrawError(f"다음 회차는 {last['round'] + 1}회여야 해요(입력: {round_no}회)")
    d = dt.date.fromisoformat(new_date)
    if d.weekday() != 5:
        raise DrawError(f"추첨일은 토요일이어야 해요: {new_date}")
    if d <= dt.date.fromisoformat(last["date"]):
        raise DrawError(f"추첨일이 직전 회차({last['date']})보다 뒤여야 해요: {new_date}")
    draws.append(entry)
    data["updatedAt"] = (today or dt.date.today()).isoformat()
    return True


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, required=True)
    ap.add_argument("--numbers", required=True)
    ap.add_argument("--bonus", type=int, required=True)
    ap.add_argument("--date")
    ap.add_argument("--file", default="draws.json")
    a = ap.parse_args(argv)
    path = Path(a.file)
    data = json.loads(path.read_text(encoding="utf-8"))
    try:
        added = add_draw(data, a.round, parse_numbers(a.numbers), a.bonus, a.date or None)
    except DrawError as e:
        print(f"실패: {e}", file=sys.stderr)
        return 1
    if added:
        path.write_text(render(data), encoding="utf-8", newline="\n")
        print(f"{a.round}회를 추가했어요.")
    else:
        print(f"{a.round}회는 이미 같은 번호로 들어 있어요. 바꾼 것 없음.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
