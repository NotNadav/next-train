import io
import json
import os
import sys
import unittest
import zipfile
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import build_schedule as bs  # noqa: E402
from gtfs_common import israel_offset, parse_gtfs_time  # noqa: E402

CONFIG = {
    "lightRail": {
        "stations": {"arl": {"name": "ארלוזורוב", "stopIds": ["A1", "A2"]}, "bg": {"name": "בן גוריון", "stopIds": ["B1", "B2"]}},
        "directions": {
            "toPetahTikva": {"label": "לכיוון פתח תקווה", "from": "arl", "to": "bg", "defaultBoard": "arl"},
            "toBatYam": {"label": "לכיוון בת ים", "from": "bg", "to": "arl", "defaultBoard": "bg"},
        },
    },
}


def csv(header, rows):
    return "\n".join([",".join(header)] + [",".join(r) for r in rows]) + "\n"


def make_feed():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("feed_info.txt", csv(["feed_start_date", "feed_end_date"], [["20261202", "20261205"]]))
        z.writestr("routes.txt", csv(["route_id", "route_type"], [["LR", "0"], ["RL", "2"], ["BUS", "3"]]))
        z.writestr("trips.txt", csv(["route_id", "service_id", "trip_id", "trip_headsign", "direction_id"], [
            ["LR", "S1", "pt1", "x", "1"],
            ["LR", "S1", "pt_late", "x", "1"],
            ["LR", "S1", "by1", "x", "0"],
            ["RL", "S1", "rail", "232", "0"],
            ["BUS", "S1", "bus", "1", "0"],
        ]))
        z.writestr("stops.txt", csv(["stop_id", "stop_name"], [
            ["A1", "ארלוזורוב"], ["A2", "ארלוזורוב"], ["B1", "בן גוריון"], ["B2", "בן גוריון"],
            ["X", "x"],
        ]))
        z.writestr("stop_times.txt", csv(["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"], [
            ["pt1", "08:40:00", "08:41:00", "A1", "10"],
            ["pt1", "08:44:00", "08:44:00", "B1", "12"],
            ["pt_late", "25:30:00", "25:30:00", "A1", "10"],
            ["pt_late", "25:33:00", "25:33:00", "B1", "12"],
            ["by1", "09:00:00", "09:00:00", "B2", "5"],
            ["by1", "09:04:00", "09:04:00", "A2", "7"],
            ["rail", "07:00:00", "07:00:00", "A1", "1"],
            ["rail", "07:10:00", "07:10:00", "B1", "2"],
            ["bus", "08:00:00", "08:00:00", "A1", "1"],
            ["bus", "08:10:00", "08:10:00", "B1", "2"],
        ]))
        z.writestr("calendar_dates.txt", csv(["service_id", "date", "exception_type"], [
            ["S1", "20261202", "1"], ["S1", "20261203", "1"], ["S1", "20261204", "2"],
        ]))
    buf.seek(0)
    return zipfile.ZipFile(buf)


class TimeConversion(unittest.TestCase):
    def test_light_rail_after_midnight_belongs_to_next_calendar_day(self):
        self.assertEqual(bs.to_local(date(2026, 12, 2), parse_gtfs_time("25:30:00")), (date(2026, 12, 3), 90))

    def test_daytime_stays_on_service_date(self):
        self.assertEqual(bs.to_local(date(2026, 12, 2), parse_gtfs_time("07:55:00")), (date(2026, 12, 2), 7 * 60 + 55))

    def test_israel_dst_rule(self):
        from datetime import datetime, timedelta
        self.assertEqual(israel_offset(datetime(2026, 12, 2, 12)), timedelta(hours=2))
        self.assertEqual(israel_offset(datetime(2026, 7, 1, 12)), timedelta(hours=3))


class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.feed = bs.load_feed(make_feed(), CONFIG)
        cls.s = bs.build(cls.feed, CONFIG, date(2026, 12, 2))

    def test_direction_by_stop_sequence(self):
        pt = self.s["lightRail"]["toPetahTikva"]["stations"]["arl"]["byDate"]
        by = self.s["lightRail"]["toBatYam"]["stations"]["bg"]["byDate"]
        self.assertEqual(pt["2026-12-02"], ["08:41"])
        self.assertEqual(by["2026-12-02"], ["09:00"])
        self.assertEqual(self.s["lightRail"]["toBatYam"]["stations"]["arl"]["byDate"]["2026-12-02"], ["09:04"])

    def test_after_midnight_trip_moves_to_next_date(self):
        pt = self.s["lightRail"]["toPetahTikva"]["stations"]["arl"]["byDate"]
        self.assertEqual(pt["2026-12-03"], ["01:30", "08:41"])
        self.assertEqual(pt["2026-12-04"], ["01:30"])

    def test_other_modes_ignored(self):
        pt = self.s["lightRail"]["toPetahTikva"]["stations"]["arl"]["byDate"]
        self.assertNotIn("08:00", pt["2026-12-02"])
        self.assertNotIn("07:00", pt["2026-12-02"])
        self.assertNotIn("train", self.s)

    def test_validate_passes(self):
        bs.validate(self.s, self.feed["mode_dates"], date(2026, 12, 2))

    def test_validate_fails_on_missing_leg(self):
        broken = json.loads(json.dumps(self.s))
        broken["lightRail"]["toBatYam"]["stations"]["bg"]["byDate"].pop("2026-12-03")
        with self.assertRaises(bs.BuildError):
            bs.validate(broken, self.feed["mode_dates"], date(2026, 12, 2))



if __name__ == "__main__":
    unittest.main()
