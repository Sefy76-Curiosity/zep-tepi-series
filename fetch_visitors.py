#!/usr/bin/env python3
"""Fetch visitor countries from GoatCounter and write public/visitors.json.

Runs inside the GitLab Pages job. The token comes from the masked CI/CD
variable GOATCOUNTER_TOKEN (read-statistics only) and is never written to
any file. If anything fails, no file is written and the page keeps showing
its "collecting data" message; the deploy is never blocked.
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = os.environ.get("GOATCOUNTER_URL", "https://zep-tepi-series.goatcounter.com").rstrip("/")
TOKEN = os.environ.get("GOATCOUNTER_TOKEN", "").strip()
OUT = os.environ.get("VISITORS_OUT", "public/visitors.json")
DAYS = 30


def get(page, params):
    url = BASE + "/api/v0/stats/" + page
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + TOKEN,
        "Content-Type": "application/json",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch(page, start):
    """Try the richest query first, then simpler ones. Returns (data, period)."""
    attempts = [
        ({"start": start, "limit": "250"}, "Last %d days" % DAYS),
        ({"start": start}, "Last %d days" % DAYS),
        ({}, "Recent visits"),
    ]
    for params, label in attempts:
        try:
            return get(page, params), label
        except (urllib.error.URLError, ValueError) as e:
            print("visitors: %s %s failed: %s" % (page, params, type(e).__name__))
        time.sleep(0.5)
    return None, None


SIZE_LABELS = {
    "phone": "Phones",
    "tablet": "Tablets and large phones",
    "desktop": "Computer monitors",
    "desktophd": "Computer monitors larger than HD",
    "unknown": "Unknown",
}


def rows(data, upper_code=False, labels=None):
    out = []
    for s in (data or {}).get("stats", []):
        try:
            n = int(s.get("count", 0))
        except (TypeError, ValueError):
            continue
        if n <= 0:
            continue
        ident = str(s.get("id", ""))
        name = str(s.get("name") or (labels or {}).get(ident) or ident or "")
        if name.strip("() ").lower() == "unknown":
            name = "Unknown"
        out.append({"code": ident.upper() if upper_code else ident, "name": name, "visits": n})
    out.sort(key=lambda r: -r["visits"])
    return out


def main():
    if not TOKEN:
        print("visitors: GOATCOUNTER_TOKEN not set, skipping")
        return 0
    now = dt.datetime.now(dt.timezone.utc)
    start = (now - dt.timedelta(days=DAYS)).strftime("%Y-%m-%dT00:00:00Z")

    data, period = fetch("locations", start)
    if data is None:
        print("visitors: giving up, no visitors.json written")
        return 0
    if data.get("more"):
        print("visitors: warning, locations has more rows than returned")
    countries = [c for c in rows(data, True) if len(c["code"]) == 2 and c["code"].isalpha()]
    result = {"countries": countries, "period": period, "updated": now.strftime("%-d %b %Y")}
    print("visitors: locations ok (%d countries, %s)" % (len(countries), period))

    # Optional breakdowns: a section that fails is simply left out.
    for key, page in (("browsers", "browsers"), ("systems", "systems"),
                      ("languages", "languages"), ("sizes", "sizes")):
        time.sleep(0.5)
        d, _ = fetch(page, start)
        if d is None:
            print("visitors: %s unavailable, skipped" % key)
            continue
        r = [{"name": x["name"], "visits": x["visits"]}
             for x in rows(d, labels=SIZE_LABELS if key == "sizes" else None)]
        result[key] = r
        print("visitors: %s ok (%d rows)" % (key, len(r)))

    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
