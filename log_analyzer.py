#!/usr/bin/env python3
"""Log File Analyzer — summarize plain-text application logs.

Parses lines like:
    2026-12-29 08:15:03 INFO  Server started on port 8080
    2026-12-29T08:15:04 [ERROR] Database connection failed
    08:15:05 WARN Cache nearly full

Reports total lines, counts per level, error rate, most repeated
messages, activity by hour, first/last timestamp and unparsed lines.
Zero dependencies; standard library only.
"""
import argparse
import json
import re
import sys
from collections import Counter

LEVELS = ("TRACE", "DEBUG", "INFO", "WARN", "WARNING", "ERROR", "CRITICAL", "FATAL")
# Optional date, time, optional bracketed level, message.
LINE_RE = re.compile(
    r"^(?:(?P<date>\d{4}-\d{2}-\d{2})[ T])?"
    r"(?P<time>\d{2}:\d{2}:\d{2})(?:[.,]\d+)?\s+"
    r"\[?(?P<level>" + "|".join(LEVELS) + r")\]?\s*[:\-]?\s*"
    r"(?P<message>.*)$",
    re.IGNORECASE,
)


def normalize_level(level):
    level = level.upper()
    return "WARN" if level == "WARNING" else level


def parse_line(line):
    """Return dict(timestamp, hour, level, message) or None if unparsed."""
    m = LINE_RE.match(line.strip())
    if not m:
        return None
    timestamp = f"{m.group('date')} {m.group('time')}" if m.group("date") else m.group("time")
    return {
        "timestamp": timestamp,
        "hour": m.group("time")[:2],
        "level": normalize_level(m.group("level")),
        "message": m.group("message").strip(),
    }


def analyze(lines, top=5, level_filter=None):
    """Analyze an iterable of raw log lines and return a report dict."""
    total = 0
    parsed = []
    unparsed = 0
    for raw in lines:
        if not raw.strip():
            continue
        total += 1
        entry = parse_line(raw)
        if entry is None:
            unparsed += 1
        else:
            parsed.append(entry)

    if level_filter:
        wanted = normalize_level(level_filter)
        parsed = [e for e in parsed if e["level"] == wanted]

    per_level = Counter(e["level"] for e in parsed)
    errors = per_level.get("ERROR", 0) + per_level.get("CRITICAL", 0) + per_level.get("FATAL", 0)
    messages = Counter(e["message"] for e in parsed if e["message"])
    by_hour = Counter(e["hour"] for e in parsed)
    timestamps = [e["timestamp"] for e in parsed]
    return {
        "total_lines": total,
        "parsed_lines": len(parsed),
        "unparsed_lines": unparsed,
        "counts_per_level": dict(sorted(per_level.items())),
        "error_rate_percent": round(errors / len(parsed) * 100, 2) if parsed else 0.0,
        "top_messages": [{"message": msg, "count": n} for msg, n in messages.most_common(top)],
        "counts_by_hour": dict(sorted(by_hour.items())),
        "first_timestamp": min(timestamps) if timestamps else None,
        "last_timestamp": max(timestamps) if timestamps else None,
    }


def format_report(report):
    lines = [
        "Log analysis",
        "============",
        f"Total lines:     {report['total_lines']}",
        f"Parsed lines:    {report['parsed_lines']}",
        f"Unparsed lines:  {report['unparsed_lines']}",
        f"First timestamp: {report['first_timestamp'] or '-'}",
        f"Last timestamp:  {report['last_timestamp'] or '-'}",
        f"Error rate:      {report['error_rate_percent']:.2f}% of parsed lines",
        "",
        "Counts per level:",
    ]
    lines += [f"  {lvl:<9} {n}" for lvl, n in report["counts_per_level"].items()] or ["  (none)"]
    lines += ["", "Top repeated messages:"]
    lines += [f"  {t['count']:>4}x  {t['message']}" for t in report["top_messages"]] or ["  (none)"]
    lines += ["", "Counts by hour:"]
    lines += [f"  {h}:00  {n}" for h, n in report["counts_by_hour"].items()] or ["  (none)"]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="log_analyzer.py",
        description="Summarize a plain-text log file: levels, error rate, top messages, hourly activity.",
    )
    parser.add_argument("file", nargs="?", default="-",
                        help="log file to analyze, or '-' / omitted to read from stdin")
    parser.add_argument("--json", action="store_true", help="output the report as JSON")
    parser.add_argument("--top", type=int, default=5, metavar="N",
                        help="how many repeated messages to show (default: 5)")
    parser.add_argument("--level", metavar="LEVEL",
                        help="only count lines at this level (e.g. ERROR, WARN, INFO)")
    args = parser.parse_args(argv)
    if args.top < 0:
        parser.error("--top must be >= 0")
    if args.level and normalize_level(args.level) not in LEVELS:
        parser.error(f"unknown level {args.level!r}; choose from {', '.join(LEVELS)}")

    if args.file == "-":
        lines = sys.stdin.readlines()
    else:
        try:
            with open(args.file, encoding="utf-8", errors="replace") as fh:
                lines = fh.readlines()
        except OSError as exc:
            print(f"error: cannot read {args.file}: {exc.strerror}", file=sys.stderr)
            return 1

    report = analyze(lines, top=args.top, level_filter=args.level)
    print(json.dumps(report, indent=2) if args.json else format_report(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
