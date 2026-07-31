#!/usr/bin/env python3
"""Build the Bordeaux-Merignac daily-high dataset used by index.html.

Source: Meteo-France "Donnees climatologiques de base - quotidiennes",
published on data.gouv.fr (dataset donnees-climatologiques-de-base-quotidiennes).
Station 33281001 BORDEAUX-MERIGNAC, parameter TX (daily maximum temperature).

Usage:  python3 build_data.py            # downloads if needed, writes data/bordeaux_tx.json
"""

import gzip
import json
import os
import urllib.request

BASE = "https://meteofrance.s3.sbg.io.cloud.ovh.net/data/synchro_ftp/BASE/QUOT"
FILES = [
    "Q_33_avant-1949_RR-T-Vent.csv.gz",
    "Q_33_previous-1950-2024_RR-T-Vent.csv.gz",
    "Q_33_latest-2025-2026_RR-T-Vent.csv.gz",
]
STATION = "33281001"
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "data", "raw")
OUT = os.path.join(HERE, "data", "bordeaux_tx.json")

# Climatology reference period for the average curve (matches the original graphic).
REF = (1991, 2020)
SMOOTH = 10  # +/- days for the centred circular moving average

# Cumulative days before each month in a common (non-leap) year.
CUM = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]


def fetch():
    os.makedirs(CACHE, exist_ok=True)
    paths = []
    for name in FILES:
        path = os.path.join(CACHE, name)
        if not os.path.exists(path):
            print("downloading", name)
            urllib.request.urlretrieve(f"{BASE}/{name}", path)
        paths.append(path)
    return paths


def doy(month, day):
    """Day index 1..365 on a fixed non-leap calendar (29 Feb shares 1 Mar's slot)."""
    return min(CUM[month - 1] + day, 365)


def read(paths):
    """-> {year: {doy: [tx, ...]}} plus the station's metadata and last observed date.

    A slot holds a list because 29 Feb shares its x position with 1 Mar; both
    observations are kept so no day is dropped from the scatter.
    """
    series, meta, latest = {}, None, ""
    for path in paths:
        with gzip.open(path, "rt", encoding="latin-1") as fh:
            head = fh.readline().rstrip("\n").split(";")
            i_num, i_date, i_tx = (head.index(c) for c in ("NUM_POSTE", "AAAAMMJJ", "TX"))
            i_name, i_lat, i_lon, i_alt = (head.index(c) for c in ("NOM_USUEL", "LAT", "LON", "ALTI"))
            for line in fh:
                row = line.rstrip("\n").split(";")
                if row[i_num] != STATION or not row[i_tx].strip():
                    continue
                date = row[i_date]
                year, month, day = int(date[:4]), int(date[4:6]), int(date[6:8])
                slot = series.setdefault(year, {}).setdefault(doy(month, day), [])
                slot.append(float(row[i_tx]))
                latest = max(latest, date)
                if meta is None:
                    meta = {
                        "id": STATION,
                        "name": row[i_name].title(),
                        "lat": float(row[i_lat]),
                        "lon": float(row[i_lon]),
                        "alt": int(row[i_alt]),
                    }
    return series, meta, latest


def average(series):
    """Smoothed mean daily high over the reference period, one value per day 1..365."""
    raw = []
    for d in range(1, 366):
        vals = [v for y in range(REF[0], REF[1] + 1) for v in series.get(y, {}).get(d, [])]
        raw.append(sum(vals) / len(vals) if vals else None)
    known = [v for v in raw if v is not None]
    fill = sum(known) / len(known)
    raw = [fill if v is None else v for v in raw]
    out = []
    for i in range(365):
        window = [raw[(i + k) % 365] for k in range(-SMOOTH, SMOOTH + 1)]
        out.append(round(sum(window) / len(window), 2))
    return out


def main():
    series, meta, latest = read(fetch())
    years = sorted(series)

    # One string per year: tenths of a degree per day 1..365, empty where no observation.
    # `extra` carries the second value of any shared slot (29 Feb / 1 Mar) as "doy:tenths".
    packed, extra = {}, {}
    for year in years:
        days = series[year]
        packed[str(year)] = ",".join(
            "" if d not in days else str(round(days[d][0] * 10)) for d in range(1, 366)
        )
        spill = [f"{d}:{round(v * 10)}" for d, vs in sorted(days.items()) for v in vs[1:]]
        if spill:
            extra[str(year)] = ",".join(spill)

    payload = {
        "station": meta,
        "source": {
            "producer": "Meteo-France",
            "dataset": "Donnees climatologiques de base - quotidiennes",
            "page": "https://www.data.gouv.fr/datasets/donnees-climatologiques-de-base-quotidiennes",
            "files": [f"{BASE}/{n}" for n in FILES],
            "parameter": "TX (daily maximum temperature, degC)",
        },
        "reference": list(REF),
        "latest": f"{latest[6:8]}/{latest[4:6]}/{latest[:4]}",
        "yearMin": years[0],
        "yearMax": years[-1],
        "days": sum(len(v) for days in series.values() for v in days.values()),
        "avg": average(series),
        "series": packed,
        "extra": extra,
    }

    blob = json.dumps(payload, separators=(",", ":"))
    with open(OUT, "w") as fh:
        fh.write(blob)
    # A <script>-loadable twin, so index.html works straight off the filesystem
    # (fetch() of a local .json is blocked by the browser's file:// origin rules).
    with open(OUT.replace(".json", ".js"), "w") as fh:
        fh.write("window.BORDEAUX_TX=" + blob + ";\n")
    print(f"{OUT}: {payload['days']} daily highs, {years[0]}-{years[-1]}, "
          f"{os.path.getsize(OUT) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
