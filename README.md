# 📋 Log File Analyzer

A zero-dependency Python CLI that summarizes plain-text application logs: how many lines at each level, how bad the error rate is, which messages repeat most, and when the activity happened.

## Features

- Parses common log shapes, with or without a date, and with plain or bracketed levels:
  - `2026-12-29 08:15:03 INFO Server started`
  - `2026-12-29T08:15:04 [ERROR] Database connection failed`
  - `08:15:05 WARN Cache nearly full` (`WARNING` is normalized to `WARN`)
- Reports total / parsed / **unparsed** lines, counts per level, error rate (ERROR + CRITICAL + FATAL as % of parsed), top repeated messages, counts by hour, and first/last timestamp
- `--json` for machine-readable output, `--top N` to size the repeated-message list, `--level LEVEL` to focus on one level
- Reads from a file or from **stdin** (`-` or no argument), so it pipes naturally: `tail -n 500 app.log | python3 log_analyzer.py -`
- Friendly errors: unreadable files and unknown levels exit non-zero with a clear message

## Tech & design decisions

- Python 3 standard library only (`argparse`, `re`, `collections.Counter`, `json`) — nothing to install
- One compiled regex describes a log line; `parse_line()` returns a small dict or `None`, and `analyze()` is a pure function over an iterable of lines, which keeps the logic trivially unit-testable
- Blank lines are ignored rather than counted as unparsed; genuinely unrecognized lines are counted and reported instead of silently dropped
- Levels are normalized (`WARNING` → `WARN`) so counts don't split across spellings

## Project structure

```
log-file-analyzer/
├── log_analyzer.py            # CLI + parser + report (single file)
├── samples/sample.log         # fictional 60-line sample log
├── tests/test_log_analyzer.py # unittest suite (9 tests)
└── LICENSE
```

## Getting started

Requires Python 3.8+. No dependencies.

```bash
python3 log_analyzer.py samples/sample.log
python3 log_analyzer.py --help
```

## Usage examples (real output)

Analyzing the bundled fictional sample:

```console
$ python3 log_analyzer.py samples/sample.log
Log analysis
============
Total lines:     60
Parsed lines:    59
Unparsed lines:  1
First timestamp: 2026-12-29 08:00:00
Last timestamp:  2026-12-29 11:18:42
Error rate:      16.95% of parsed lines

Counts per level:
  CRITICAL  1
  DEBUG     9
  ERROR     9
  INFO      31
  WARN      9

Top repeated messages:
     5x  Request handled in 42ms
     5x  Cache hit for key user:1042
     5x  Query executed: SELECT orders
     5x  User signed in
     5x  Cache nearly full (87%)

Counts by hour:
  08:00  20
  09:00  18
  10:00  18
  11:00  3
```

Focusing on errors only (`--level ERROR --top 2`):

```console
$ python3 log_analyzer.py --level ERROR --top 2 samples/sample.log
Log analysis
============
Total lines:     60
Parsed lines:    9
Unparsed lines:  1
First timestamp: 2026-12-29 08:03:57
Last timestamp:  2026-12-29 11:18:42
Error rate:      100.00% of parsed lines

Counts per level:
  ERROR     9

Top repeated messages:
     5x  Database connection failed
     4x  Payment gateway timeout

Counts by hour:
  08:00  2
  09:00  4
  10:00  2
  11:00  1
```

JSON output (`--json --top 3`, truncated here) uses the same fields: `total_lines`, `parsed_lines`, `unparsed_lines`, `counts_per_level`, `error_rate_percent`, `top_messages`, `counts_by_hour`, `first_timestamp`, `last_timestamp`.

## Tests

```bash
python3 -m unittest discover -s tests -v
# Ran 9 tests ... OK
```

The suite covers standard/bracketed/ISO-`T`/time-only lines, `WARNING` normalization, unparsed detection, counts, error rate, top messages, hourly buckets, the `--level` filter and empty input.

## Roadmap

- [ ] Optional `--since` / `--until` time-window filtering
- [ ] Support for JSON-lines logs
- [ ] ASCII histogram of hourly activity

## Disclaimer

Demo project. The bundled `samples/sample.log` is entirely fictional. The parser targets common plain-text log shapes; it is not a replacement for a full log-management platform.

## License

MIT — see [LICENSE](LICENSE).
