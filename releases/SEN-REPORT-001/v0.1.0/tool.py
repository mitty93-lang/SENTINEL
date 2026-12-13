# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""ReportTempo: offline security-report intake and triage metrics."""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import io
import json
import math
from pathlib import Path
import re
from statistics import median
import sys

ATTR = "Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
FIELDS = ["id", "channel", "received_at", "triaged_at"]
TOKEN = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}", re.ASCII)
DATE = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:Z|[+-]\d\d:\d\d)", re.ASCII)
CAP = 8 * 1024 * 1024


def stamp(s):
    if not DATE.fullmatch(s):
        raise ValueError("expected a timestamp with seconds and explicit UTC offset")
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)
    except (OverflowError, ValueError) as e:
        raise ValueError("invalid timestamp") from e


def parse(raw, at):
    if len(raw) > CAP:
        raise ValueError("input exceeds 8 MiB")
    rows = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if next(rows, None) != FIELDS:
        raise ValueError("expected header: " + ",".join(FIELDS))
    seen = set()
    for idx, row in enumerate(rows, 2):
        if idx > 50001:
            raise ValueError("input exceeds 50,000 rows")
        try:
            if len(row) != 4 or not TOKEN.fullmatch(row[0]) or not TOKEN.fullmatch(row[1]):
                raise ValueError("expected opaque ID and channel keys")
            k, channel, received, triaged = row
            if k in seen:
                raise ValueError("duplicate report ID")
            seen.add(k)
            received = stamp(received)
            triaged = stamp(triaged) if triaged else None
            if received > at or triaged is not None and not received <= triaged <= at:
                raise ValueError("event timestamps out of order or beyond snapshot")
        except ValueError as e:
            raise ValueError(f"CSV record {idx}: {e}") from e
        yield channel, received, triaged


def estimate(rows, at, sla):
    durations = []
    ages = []
    attained = 0
    open_breached = 0
    for received, triaged in rows:
        if triaged is None:
            age = int((at - received).total_seconds())
            ages.append(age)
            open_breached += age > sla
        else:
            delay = int((triaged - received).total_seconds())
            durations.append(delay)
            attained += delay <= sla

    n = len(durations)
    pending = len(ages) - open_breached
    # Triaged reports and open reports past the deadline have a known SLA outcome.
    denom = n + open_breached
    durations.sort()
    return {
        "reports": n + len(ages), "triaged": n, "open": len(ages),
        "triaged_within_sla": attained, "triaged_over_sla": n - attained,
        "open_over_sla": open_breached, "open_within_sla_window": pending,
        "sla_known_outcomes": denom,
        "sla_attainment_percent": round(100 * attained / denom, 2) if denom else None,
        "median_triage_seconds": median(durations) if n else None,
        "p90_triage_seconds": durations[math.ceil(.9 * n) - 1] if n else None,
        "oldest_open_seconds": max(ages, default=None)
    }


def report(raw, at, sla, minimum):
    if not 1 <= sla <= 31_536_000 or not 1 <= minimum <= 50_000:
        raise ValueError("SLA seconds or channel minimum out of range")
    by = {}
    all_rows = []
    for channel, received, triaged in parse(raw, at):
        by.setdefault(channel, []).append((received, triaged))
        all_rows.append((received, triaged))
    return {
        "schema": "sentinel.reporting-metrics.v1",
        "attribution": ATTR, "input_sha256": hashlib.sha256(raw).hexdigest(),
        "as_of": at.isoformat().replace("+00:00", "Z"),
        "sla_seconds": sla, "minimum_channel_size": minimum,
        "totals": estimate(all_rows, at, sla),
        "channels": {key: estimate(by[key], at, sla)
                     for key in sorted(by) if len(by[key]) >= minimum},
        "omitted_channel_count": sum(len(v) < minimum for v in by.values())
    }


def to_csv(summary):
    output = io.StringIO(newline="")
    columns = list(summary["totals"])
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["scope", "channel", "as_of", "input_sha256", *columns])
    for scope, channel, row in [
        ("total", "", summary["totals"]),
        *(("channel", k, v) for k, v in summary["channels"].items())
    ]:
        writer.writerow([scope, channel, summary["as_of"], summary["input_sha256"],
                         *(row[k] for k in columns)])
    return output.getvalue()


def main(argv=None):
    print(ATTR, file=sys.stderr)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv_path", type=Path)
    p.add_argument("--as-of", required=True, type=stamp)
    p.add_argument("--sla-seconds", type=int, required=True)
    p.add_argument("--minimum-channel-size", type=int, default=5)
    p.add_argument("--format", choices=("json", "csv"), default="json")
    a = p.parse_args(argv)
    try:
        with a.csv_path.open("rb") as f:
            summary = report(f.read(CAP + 1), a.as_of, a.sla_seconds, a.minimum_channel_size)
    except (ValueError, OSError, csv.Error) as e:
        p.exit(2, f"reporttempo: {e}\n")
    if a.format == "json":
        print(json.dumps(summary, indent=2, sort_keys=True))
    else:
        print(to_csv(summary), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
