"""Scrape ASMC 'Latest Weather and Haze Situation' text (and outlook) for a date range."""
import argparse, csv, re, sys, time
from datetime import date, timedelta
import requests
from bs4 import BeautifulSoup

BASE = "https://asmc.asean.org/wp-content/themes/asmctheme/page-functions/functions-ajax-haze-{}.php"

def fetch(s, kind, d):
    for attempt in range(1, 5):
        try:
            r = s.post(BASE.format(kind), data={"date": f"{d.day} {d:%b}, {d.year}"}, timeout=60,
                       headers={"Referer": "https://asmc.asean.org/home/", "X-Requested-With": "XMLHttpRequest"})
            if r.status_code == 200:
                r.encoding = "utf-8"
                return re.sub(r"\s+", " ", BeautifulSoup(r.text, "html.parser").get_text(" ")).strip()
            print(f"[warn] HTTP {r.status_code} {kind} {d}", file=sys.stderr)
        except requests.RequestException as e:
            print(f"[warn] {e}", file=sys.stderr)
        time.sleep(2 * attempt)
    return ""

ap = argparse.ArgumentParser()
ap.add_argument("--start", required=True); ap.add_argument("--end", required=True)
a = ap.parse_args()
s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (compatible; haze-scraper)"
d, end = date.fromisoformat(a.start), date.fromisoformat(a.end)
rows = []
while d <= end:
    rows.append([d.isoformat(), fetch(s, "content", d), fetch(s, "outlook", d)])
    print("ROW", d, "|", rows[-1][1], flush=True)
    d += timedelta(days=1); time.sleep(0.5)
with open("data/haze_map_text.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["date", "situation", "outlook"]); w.writerows(rows)
