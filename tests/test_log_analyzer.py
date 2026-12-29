import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from log_analyzer import analyze, parse_line  # noqa: E402

SAMPLE = [
    "2026-12-29 08:00:01 INFO Server started",
    "2026-12-29 08:01:02 [ERROR] Database connection failed",
    "2026-12-29T08:02:03 WARNING Cache nearly full",
    "2026-12-29 09:00:04 INFO Server started",
    "this line has no timestamp or level",
    "",
]


class TestParseLine(unittest.TestCase):
    def test_standard_line(self):
        e = parse_line("2026-12-29 08:15:03 INFO  Server started on port 8080")
        self.assertEqual(e["level"], "INFO")
        self.assertEqual(e["hour"], "08")
        self.assertEqual(e["message"], "Server started on port 8080")
        self.assertEqual(e["timestamp"], "2026-12-29 08:15:03")

    def test_bracketed_level_and_iso_separator(self):
        e = parse_line("2026-12-29T08:15:04 [ERROR] Database connection failed")
        self.assertEqual(e["level"], "ERROR")
        self.assertEqual(e["message"], "Database connection failed")

    def test_time_only_and_warning_normalized(self):
        e = parse_line("08:15:05 WARNING Cache nearly full")
        self.assertEqual(e["level"], "WARN")
        self.assertEqual(e["timestamp"], "08:15:05")

    def test_unparsed_returns_none(self):
        self.assertIsNone(parse_line("just some free text"))
        self.assertIsNone(parse_line("2026-12-29 no time here INFO nope"))


class TestAnalyze(unittest.TestCase):
    def test_counts_and_unparsed(self):
        r = analyze(SAMPLE)
        self.assertEqual(r["total_lines"], 5)       # blank line ignored
        self.assertEqual(r["parsed_lines"], 4)
        self.assertEqual(r["unparsed_lines"], 1)
        self.assertEqual(r["counts_per_level"], {"ERROR": 1, "INFO": 2, "WARN": 1})

    def test_error_rate_and_top_messages(self):
        r = analyze(SAMPLE, top=1)
        self.assertEqual(r["error_rate_percent"], 25.0)
        self.assertEqual(r["top_messages"], [{"message": "Server started", "count": 2}])

    def test_by_hour_and_timestamps(self):
        r = analyze(SAMPLE)
        self.assertEqual(r["counts_by_hour"], {"08": 3, "09": 1})
        self.assertEqual(r["first_timestamp"], "2026-12-29 08:00:01")
        self.assertEqual(r["last_timestamp"], "2026-12-29 09:00:04")

    def test_level_filter(self):
        r = analyze(SAMPLE, level_filter="error")
        self.assertEqual(r["parsed_lines"], 1)
        self.assertEqual(r["counts_per_level"], {"ERROR": 1})
        self.assertEqual(r["error_rate_percent"], 100.0)

    def test_empty_input(self):
        r = analyze([])
        self.assertEqual(r["total_lines"], 0)
        self.assertEqual(r["error_rate_percent"], 0.0)
        self.assertIsNone(r["first_timestamp"])


if __name__ == "__main__":
    unittest.main()
