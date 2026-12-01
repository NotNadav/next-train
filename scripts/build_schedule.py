import argparse
import json
import os
import sys
import zipfile
from collections import defaultdict
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gtfs_common import get_feed, israel_now, parse_gtfs_time, parse_ymd, read_csv  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIGHT_RAIL = "0"


class BuildError(Exception):
    pass


def to_local(service_date, minutes):
    """GTFS time (minutes past service-date midnight, may exceed 24h) -> (calendar date, minute of day)."""
    return service_date + timedelta(days=minutes // 1440), minutes % 1440


def hhmm(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def load_feed(zf, config):
    feed_end = None
    for r in read_csv(zf, "feed_info.txt"):
        feed_end = parse_ymd(r["feed_end_date"])

    route_type = {}
    for r in read_csv(zf, "routes.txt"):
        if r["route_type"] == LIGHT_RAIL:
            route_type[r["route_id"]] = r["route_type"]

    trips = {}
    for t in read_csv(zf, "trips.txt"):
        rt = route_type.get(t["route_id"])
        if rt:
            trips[t["trip_id"]] = (rt, t["service_id"])

    wanted = set()
    for st in config["lightRail"]["stations"].values():
        wanted.update(st["stopIds"])

    calls = defaultdict(dict)
    for st in read_csv(zf, "stop_times.txt"):
        tid = st["trip_id"]
        sid = st["stop_id"]
        if tid in trips and sid in wanted:
            calls[tid][sid] = (int(st["stop_sequence"]), parse_gtfs_time(st["arrival_time"]), parse_gtfs_time(st["departure_time"]))

    service_dates = defaultdict(set)
    for r in read_csv(zf, "calendar_dates.txt"):
        if r["exception_type"] == "1":
            service_dates[r["service_id"]].add(parse_ymd(r["date"]))

    mode_dates = defaultdict(set)
    for rt, sid in trips.values():
        mode_dates[rt].update(service_dates.get(sid, ()))

    return {
        "feed_end": feed_end,
        "trips": trips,
        "calls": calls,
        "service_dates": service_dates,
        "mode_dates": mode_dates,
    }


def first_call(calls, stop_ids):
    hits = [calls[s] for s in stop_ids if s in calls]
    return min(hits) if hits else None


def build(feed, config, today):
    trips, calls, sdates = feed["trips"], feed["calls"], feed["service_dates"]
    end = feed["feed_end"] or today + timedelta(days=10)

    def in_range(d):
        return today <= d <= end

    lr_cfg = config["lightRail"]
    stations = lr_cfg["stations"]
    light = {}
    for key, d in lr_cfg["directions"].items():
        a_ids, b_ids = stations[d["from"]]["stopIds"], stations[d["to"]]["stopIds"]
        per_station = {d["from"]: defaultdict(set), d["to"]: defaultdict(set)}
        for tid, c in calls.items():
            _, sid = trips[tid]
            a, b = first_call(c, a_ids), first_call(c, b_ids)
            if not (a and b and a[0] < b[0]):
                continue
            for sd in sdates.get(sid, ()):
                for st_key, call in ((d["from"], a), (d["to"], b)):
                    day, m = to_local(sd, call[2])
                    if in_range(day):
                        per_station[st_key][day.isoformat()].add(m)
        light[key] = {
            "label": d["label"],
            "defaultBoard": d["defaultBoard"],
            "boardName": stations[d["defaultBoard"]]["name"],
            "stations": {
                st_key: {
                    "name": stations[st_key]["name"],
                    "byDate": {day: [hhmm(m) for m in sorted(ms)] for day, ms in sorted(by.items())},
                }
                for st_key, by in per_station.items()
            },
        }


    return {
        "generatedAt": israel_now().isoformat(timespec="seconds"),
        "feedEndDate": end.isoformat(),
        "lightRail": light,
    }


def validate(schedule, mode_dates, today):
    problems = []
    days = [today + timedelta(days=i) for i in range(2)]
    legs = []
    for key, d in schedule["lightRail"].items():
        for st_key, st in d["stations"].items():
            legs.append((f"lightRail.{key}.{st_key}", LIGHT_RAIL, st["byDate"]))
    for name, mode, by in legs:
        if not any(by.values()):
            problems.append(f"{name}: no departures at all")
            continue
        for day in days:
            if day in mode_dates.get(mode, ()) and not by.get(day.isoformat()):
                problems.append(f"{name}: no departures on {day} although the mode runs that day")
    if problems:
        raise BuildError("\n".join(problems))


def main(argv=None):
    ap = argparse.ArgumentParser(description="GTFS zip -> schedule.json")
    ap.add_argument("--zip", help="local GTFS zip (default: download / reuse .cache/gtfs.zip)")
    ap.add_argument("--config", default=os.path.join(ROOT, "config.json"))
    ap.add_argument("--out", default=os.path.join(ROOT, "out", "schedule.json"))
    ap.add_argument("--today", help="YYYY-MM-DD override (default: today in Israel)")
    args = ap.parse_args(argv)

    with open(args.config, encoding="utf-8") as f:
        config = json.load(f)
    today = date.fromisoformat(args.today) if args.today else israel_now().date()

    with zipfile.ZipFile(get_feed(args.zip)) as zf:
        feed = load_feed(zf, config)
    schedule = build(feed, config, today)
    try:
        validate(schedule, feed["mode_dates"], today)
    except BuildError as e:
        print(f"VALIDATION FAILED, not writing output:\n{e}", file=sys.stderr)
        return 1

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    tmp = args.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(schedule, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, args.out)
    print(f"wrote {args.out} ({os.path.getsize(args.out) // 1024} KB)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
