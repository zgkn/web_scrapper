"""Build a verbatim table of MSS Haze Situation Updates (one row per date)."""
import argparse, re, sys, time
from datetime import date, timedelta

import requests
from bs4 import BeautifulSoup
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

BASE = "https://www.weather.gov.sg/haze-situation-update-{}-{}-{}/"
MONTHS = ("january february march april may june july august september "
          "october november december").split()
SECTIONS = ["Update on Hotspot and Haze Situation", "Activity Guidelines"]
COLS = ["Date", "Opening (air quality)"] + SECTIONS + ["URL"]


def parse(html):
    """Return {column: text} from one page, or None if no advisory body is found."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer"]):
        tag.decompose()
    for br in soup.find_all("br"):
        br.replace_with("\n")
    for tag in soup.find_all(["p", "div", "li", "h1", "h2", "h3", "h4", "tr", "figcaption"]):
        tag.insert_before("\n")
        tag.append("\n")
    lines = [l.replace("\xa0", " ").strip() for l in soup.get_text().split("\n")]
    lines = [l for l in lines if l]

    start = next((i for i, l in enumerate(lines) if re.match(r"Singapore,\s*\d", l)), None)
    if start is None:
        return None
    out, current, ended = {}, "Opening (air quality)", False
    for line in lines[start:]:
        if re.fullmatch(r"[–—-]\s*End\s*[–—-]", line, re.I):
            ended = True
            break
        heading = next((s for s in SECTIONS if line.lower().rstrip(":") == s.lower()), None)
        if heading:
            current = heading
            continue
        out.setdefault(current, []).append(line)
    if not ended:
        print("  WARNING: no '- End -' marker; check this row for stray footer text")
    return {k: "\n".join(v) for k, v in out.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2026-08-01")
    ap.add_argument("--end", default="2026-11-07")
    ap.add_argument("--out", default="haze_advisories.xlsx")
    a = ap.parse_args()

    session = requests.Session()
    session.headers["User-Agent"] = "haze-advisory-compiler/1.0"
    rows, missing, failed = [], [], []
    day, end = date.fromisoformat(a.start), date.fromisoformat(a.end)
    while day <= end:
        month = MONTHS[day.month - 1]
        urls = dict.fromkeys(BASE.format(d, month, day.year) for d in (f"{day.day:02d}", day.day))
        row, error = None, None
        for url in urls:
            try:
                r = session.get(url, timeout=30)
                if r.status_code == 404:
                    continue
                r.raise_for_status()
                row = parse(r.content)
                if row:
                    row.update({"Date": day.isoformat(), "URL": url})
                    break
                error = "page found but no advisory text"
            except requests.RequestException as e:
                error = str(e)
            time.sleep(1)
        if row:
            rows.append(row)
            print(day, "OK")
        elif error:
            failed.append(f"{day}: {error}")
            print(day, "FAILED", error)
        else:
            missing.append(day.isoformat())
        day += timedelta(days=1)
        time.sleep(1)

    wb = Workbook()
    ws = wb.active
    ws.title = "Advisories"
    ws.append(COLS)
    for row in rows:
        ws.append([row.get(c, "") for c in COLS])
    for letter, width in zip("ABCDE", (12, 50, 80, 60, 40)):
        ws.column_dimensions[letter].width = width
    for cells in ws.iter_rows():
        for c in cells:
            c.alignment = Alignment(wrap_text=True, vertical="top")
            if c.data_type == "f":
                c.data_type = "s"
    for c in ws[1]:
        c.font = Font(bold=True)
    ws.freeze_panes = "B2"
    log = wb.create_sheet("Log")
    log.append(["Failed (check by hand)"])
    for f in failed:
        log.append([f])
    log.append(["No page found"])
    for m in missing:
        log.append([m])
    wb.save(a.out)
    print(f"{len(rows)} advisories, {len(missing)} dates with no page, {len(failed)} failures -> {a.out}")
    if not rows:
        sys.exit("No advisories extracted.")


if __name__ == "__main__":
    main()
