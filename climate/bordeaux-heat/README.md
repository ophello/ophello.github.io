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
highlighted subset. Titles and the legend are HTML overlaid on the plot box, positioned
from the canvas margins exported as the `--pl/--pr/--pt/--pb` custom properties. The
credit line sits below the plot's own border, outside that overlay. The two record-list
boxes (hottest days in vs. out of the selection) are currently hidden — `display: none`
on `.records` — pending a decision on how they should look; the markup and data behind
them are untouched.

The grey curve is the mean daily high over the 1991–2020 reference period, smoothed with
a ±10-day centred circular moving average.

The red curve is that same calculation run over whichever years are selected, redrawn on
every change, so the selection can be read against the climatology directly. It differs
from the grey one in not filling gaps: a day with no observation inside the selection
produces no point and breaks the line, and the smoothing window averages only the
neighbouring days that exist. Otherwise a part-year selection such as 2026, whose data
stops on 29 July, would be given an invented autumn.

## The slider

A pill with a handle at each end, spanning 1920–2026:

- drag the **left handle** to slide the whole window with its span fixed
- drag the **right handle** to set the span; it stops at the left handle rather than
  crossing it, so the range never inverts, and won't shrink the span below 10 years
- drag the **pill** to slide the window, same as the left handle
- press the **track** left of the pill to move the window's start there, right of it to
  stretch the end there
- **arrow keys** step by one year, **Shift** or **PageUp/PageDown** by ten, **Home/End** jump
  to the ends; both handles and the pill are focusable, and each key does whatever its
  handle does — the left one carries the window along, the right one resizes it

Every dot in the scatter keeps one fixed size; only the opacity of the highlight eases
off as the selection widens, so a century-wide range does not fill in as a solid block.
The left handle carries three grip lines, the visual cue that it is picked up and moved
rather than pulled like the right one. Days ≥ 40 °C stay marked: dark when outside the
selection, large and red when inside. Hovering the plot gives the date and temperature
of the nearest observation.
