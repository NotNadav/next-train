import argparse
import os
import sys
import zipfile
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gtfs_common import get_feed, read_csv  # noqa: E402

LR_NAMES = ["ארלוזורוב", "בן גוריון"]
RED_LINE_MARK = "קו אדום"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", help="use a local GTFS zip instead of downloading")
    args = ap.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    zf = zipfile.ZipFile(get_feed(args.zip))

    for r in read_csv(zf, "feed_info.txt"):
        print(f"feed: {r.get('feed_start_date')} .. {r.get('feed_end_date')}  version={r.get('feed_version')}")

    routes = {r["route_id"]: r for r in read_csv(zf, "routes.txt") if r["route_type"] == "0"}
    trips = {t["trip_id"]: t for t in read_csv(zf, "trips.txt") if t["route_id"] in routes}

    stops = {}
    cand = set()
    for s in read_csv(zf, "stops.txt"):
        stops[s["stop_id"]] = s
        if any(n in s["stop_name"] for n in LR_NAMES):
            cand.add(s["stop_id"])

    calls = defaultdict(list)
    last_stop = {}
    for st in read_csv(zf, "stop_times.txt"):
        tid = st["trip_id"]
        if tid not in trips:
            continue
        seq = int(st["stop_sequence"])
        prev = last_stop.get(tid)
        if prev is None or seq > prev[0]:
            last_stop[tid] = (seq, st["stop_id"])
        if st["stop_id"] in cand:
            calls[st["stop_id"]].append(tid)

    print("\n===== LIGHT RAIL (route_type 0) =====")
    for sid in sorted(calls, key=lambda s: (stops[s]["stop_name"], s)):
        s = stops[sid]
        if RED_LINE_MARK not in s.get("stop_desc", ""):
            print(f"\n-- skipped (not Red Line): {sid} {s['stop_name']} | {s.get('stop_desc', '')}")
            continue
        print(
            f"\nstop_id={sid} code={s.get('stop_code')} name={s['stop_name']!r}\n"
            f"  desc={s.get('stop_desc')!r}\n"
            f"  parent={s.get('parent_station')!r} platform={s.get('platform_code')!r} "
            f"lat={s.get('stop_lat')} lon={s.get('stop_lon')}"
        )
        combos = defaultdict(int)
        for t in calls[sid]:
            tr = trips[t]
            rt = routes[tr["route_id"]]
            dest = stops.get(last_stop[t][1], {}).get("stop_name", "?")
            combos[(rt["route_id"], rt.get("route_short_name"), tr.get("trip_headsign"), tr.get("direction_id"), dest)] += 1
        for (rid, short, hs, did, dest), n in sorted(combos.items(), key=lambda kv: -kv[1]):
            print(f"    route={rid} line={short!r} headsign={hs!r} dir={did} last_stop={dest!r}  trips={n}")


if __name__ == "__main__":
    main()
