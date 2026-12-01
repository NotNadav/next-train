import csv
import io
import os
import sys
import time
import urllib.request
import zipfile
from datetime import date, datetime, timedelta, timezone

BASE_URL = "https://gtfs.mot.gov.il/gtfsfiles/"
FEED_NAMES = ["Gtfs_10_days.zip", "israel-public-transportation.zip"]
_CACHE_ROOT = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), ".cache")
DEFAULT_CACHE = os.path.join(_CACHE_ROOT, "next-train", "gtfs.zip")

try:
    from zoneinfo import ZoneInfo

    _IL_TZ = ZoneInfo("Asia/Jerusalem")
except Exception:
    _IL_TZ = None


def _last_sunday(year, month):
    d = date(year, month + 1, 1) - timedelta(days=1) if month < 12 else date(year, 12, 31)
    return d - timedelta(days=(d.weekday() + 1) % 7)


def israel_offset(local_dt):
    if _IL_TZ is not None:
        return local_dt.replace(tzinfo=_IL_TZ).utcoffset()
    y = local_dt.year
    dst_start = datetime.combine(_last_sunday(y, 3) - timedelta(days=2), datetime.min.time()).replace(hour=2)
    dst_end = datetime.combine(_last_sunday(y, 10), datetime.min.time()).replace(hour=2)
    naive = local_dt.replace(tzinfo=None)
    return timedelta(hours=3) if dst_start <= naive < dst_end else timedelta(hours=2)


def israel_now():
    utc = datetime.now(timezone.utc).replace(tzinfo=None)
    guess = utc + timedelta(hours=2)
    off = israel_offset(guess)
    local = utc + off
    off = israel_offset(local)
    return (utc + off).replace(tzinfo=timezone(off))


def _get(url, dest, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": "next-train-gtfs/1.0"})
    tmp = dest + ".part"
    with urllib.request.urlopen(req, timeout=timeout) as resp, open(tmp, "wb") as out:
        while True:
            chunk = resp.read(1 << 20)
            if not chunk:
                break
            out.write(chunk)
    if not zipfile.is_zipfile(tmp):
        os.remove(tmp)
        raise ValueError(f"{url} did not return a valid zip")
    os.replace(tmp, dest)


def download_feed(dest=DEFAULT_CACHE, retries=3, timeout=120, log=sys.stderr):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    errors = []
    for name in FEED_NAMES:
        url = BASE_URL + name
        for attempt in range(1, retries + 1):
            try:
                print(f"downloading {url} (attempt {attempt})", file=log)
                _get(url, dest, timeout)
                return dest
            except Exception as e:
                errors.append(f"{name} #{attempt}: {e}")
                time.sleep(5 * attempt)
    raise RuntimeError("feed download failed:\n" + "\n".join(errors))


def get_feed(zip_path=None, max_age_hours=20):
    if zip_path:
        return zip_path
    if os.path.exists(DEFAULT_CACHE) and zipfile.is_zipfile(DEFAULT_CACHE):
        age = (time.time() - os.path.getmtime(DEFAULT_CACHE)) / 3600
        if age < max_age_hours:
            return DEFAULT_CACHE
    return download_feed()


def read_csv(zf, name):
    with zf.open(name) as raw:
        yield from csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))


def parse_gtfs_time(s):
    h, m, _ = s.strip().split(":")
    return int(h) * 60 + int(m)


def parse_ymd(s):
    return date(int(s[:4]), int(s[4:6]), int(s[6:8]))
