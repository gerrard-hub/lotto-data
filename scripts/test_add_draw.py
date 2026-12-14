import datetime as dt
import json
import unittest
from pathlib import Path

from add_draw import DrawError, add_draw, parse_numbers, render

ROOT = Path(__file__).resolve().parent.parent


def sample():
    return {"updatedAt": "2026-12-13", "draws": [
        {"round": 1253, "date": "2026-12-05", "numbers": [6, 12, 16, 20, 32, 41], "bonus": 18},
        {"round": 1254, "date": "2026-12-12", "numbers": [24, 33, 36, 39, 41, 43], "bonus": 23},
    ]}


class AddDrawTest(unittest.TestCase):
    def test_render_matches_current_file_byte_for_byte(self):
        raw = (ROOT / "draws.json").read_bytes().decode("utf-8")
        self.assertEqual(render(json.loads(raw)), raw)

    def test_adds_next_round_with_default_saturday(self):
        d = sample()
        self.assertTrue(add_draw(d, 1255, [3, 11, 19, 27, 35, 44], 8, today=dt.date(2026, 12, 19)))
        self.assertEqual(d["draws"][-1], {"round": 1255, "date": "2026-12-19", "numbers": [3, 11, 19, 27, 35, 44], "bonus": 8})
        self.assertEqual(d["updatedAt"], "2026-12-19")

    def test_same_values_again_is_noop(self):
        d = sample()
        self.assertFalse(add_draw(d, 1254, [24, 33, 36, 39, 41, 43], 23))
        self.assertEqual(len(d["draws"]), 2)

    def test_rejects_conflicting_existing_round(self):
        with self.assertRaises(DrawError):
            add_draw(sample(), 1254, [1, 2, 3, 4, 5, 6], 7)

    def test_rejects_round_gap(self):
        with self.assertRaises(DrawError):
            add_draw(sample(), 1256, [1, 2, 3, 4, 5, 6], 7)

    def test_rejects_bonus_overlap_and_range(self):
        with self.assertRaises(DrawError):
            add_draw(sample(), 1255, [1, 2, 3, 4, 5, 6], 6)
        with self.assertRaises(DrawError):
            add_draw(sample(), 1255, [1, 2, 3, 4, 5, 6], 46)

    def test_rejects_non_saturday_date(self):
        with self.assertRaises(DrawError):
            add_draw(sample(), 1255, [1, 2, 3, 4, 5, 6], 7, date="2026-12-18")

    def test_parse_numbers(self):
        self.assertEqual(parse_numbers("44, 3 11,19 27 35"), [3, 11, 19, 27, 35, 44])
        for bad in ("1 2 3 4 5", "1 2 3 4 5 5", "0 2 3 4 5 6", "1 2 3 4 5 46", "a b c d e f"):
            with self.assertRaises(DrawError):
                parse_numbers(bad)


if __name__ == "__main__":
    unittest.main()
