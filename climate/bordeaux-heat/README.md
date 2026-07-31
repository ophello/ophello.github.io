# Daily High Temperature — Bordeaux-Mérignac (1920–2026)

A web recreation of Nahel Belgherze's (@WxNB_) daily-high scatter plot, plus a draggable
year-range slider that highlights every observation inside the selected range.

Open `index.html` directly in a browser — no server needed.

## The source data

The original graphic credits *Météo-France, via data.gouv.fr*. The exact dataset is:

- **Dataset:** [Données climatologiques de base — quotidiennes](https://www.data.gouv.fr/datasets/donnees-climatologiques-de-base-quotidiennes)
  (Météo-France, on data.gouv.fr). 628 resources, split by department and period.
- **Station:** `33281001` BORDEAUX-MERIGNAC — 44.8307 N, 0.6913 W, 47 m.
- **Parameter:** `TX`, the daily maximum temperature in °C.
- **Files** (department 33, Gironde) under
  `https://meteofrance.s3.sbg.io.cloud.ovh.net/data/synchro_ftp/BASE/QUOT/`:
  - `Q_33_avant-1949_RR-T-Vent.csv.gz` — 1920–1949
  - `Q_33_previous-1950-2024_RR-T-Vent.csv.gz` — 1950–2024
  - `Q_33_latest-2025-2026_RR-T-Vent.csv.gz` — 2025–2026 (updated daily)

Those three cover exactly 1920–2026, the extremes period printed on the original.

The extraction reproduces the original's numbers exactly, which is the check that the
source is right: **5 days ≥ 40 °C in 1920–2025** (11/08/2025 41.6, 18/06/2022 40.5,
18/07/2022 40.1, 23/07/2019 41.2, 04/08/2003 40.7) and **6 in 2026** (23/06 42.5,
22/06 41.9, 24/06 41.8, 07/07 40.8, 29/07 40.7, 25/06 40.2), with the latest
observation on 29/07/2026 — the same values, dates and counts as the graphic.

## Rebuilding

```bash
python3 build_data.py
```

Downloads the three files into `data/raw/` (skipped if already there) and writes
`data/bordeaux_tx.json` plus `data/bordeaux_tx.js`. The page loads the `.js` twin so it
works over `file://`, where `fetch()` of a local `.json` is blocked; the `.json` is the
same payload for any other use. Re-run it to pick up new days — the 2025–2026 file is
refreshed daily upstream.

36,575 daily highs. Each is packed as tenths of a degree into one string per year,
indexed by day of the year on a fixed 365-day calendar; 29 February shares 1 March's
slot, and the overflow value is carried in `extra` so no observation is lost.

## How the chart is drawn

`index.html` is self-contained apart from the data file. The scatter is a `<canvas>`
(36.5k points is too many for SVG nodes); the background layer — gridlines, all
observations in grey, the 40 °C threshold, the climatological average — is rendered once
into an offscreen canvas and blitted on every frame, so dragging only repaints the
highlighted subset. Titles, legend, record lists and credits are HTML overlaid on the
plot box, positioned from the canvas margins exported as the `--pl/--pr/--pt/--pb`
custom properties.

The grey curve is the mean daily high over the 1991–2020 reference period, smoothed with
a ±10-day centred circular moving average.

## The slider

A pill with a handle at each end, spanning 1920–2026:

- drag either **handle** to move that end; dragging one past the other hands over the drag
- drag the **pill** to slide the whole window with its span fixed
- press anywhere on the **track** to bring the nearer end there
- **arrow keys** step by one year, **Shift** or **PageUp/PageDown** by ten, **Home/End** jump
  to the ends; both handles and the pill are focusable
- the three chips are shortcuts for 2026, the last 30 years, and all years

Highlighted dots grow and become more opaque as the selection narrows, so a single year
reads clearly while a century-wide selection does not turn into a solid block. Days
≥ 40 °C stay marked: dark when outside the selection, large and red when inside. Hovering
the plot gives the date and temperature of the nearest observation.
