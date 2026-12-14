#!/usr/bin/env python3
"""Energy lost to a fixed export limit, from hourly PVGIS solar data.

Reproduces the loss figures behind the post (footnote on the school roof and the inputs in
estimates.py). Standard library only; needs internet access to the EU's PVGIS API.

  python3 loss_model.py                      # all cases, Cardiff, London and Leeds, 2018-2023
  python3 loss_model.py --pvgis-json f.json  # use a saved PVGIS response instead (one site)

Exported energy lost in an hour = max(0, solar output - on-site load - export limit).
PVGIS v5.3, PVGIS-SARAH3, 14% system losses. Hourly data slightly understates clipping.

Load profiles are copied from the original phase1/loss-model/pv_cap_losses.js. That script didn't
record the commercial roof's panel size; 280 kWp was found by --calibrate-commercial.
"""
import argparse
import json
import urllib.request
from datetime import datetime

API = ("https://re.jrc.ec.europa.eu/api/v5_3/seriescalc?lat={lat}&lon={lon}&peakpower=1&loss=14"
       "&angle={tilt}&aspect={aspect}&startyear=2018&endyear=2023&pvcalculation=1"
       "&raddatabase=PVGIS-SARAH3&outputformat=json")
SITES = {"Cardiff": (51.48, -3.18), "London": (51.51, -0.13), "Leeds": (53.80, -1.55)}
GEOMETRIES = {"south 35deg": [(35, 0, 1.0)], "south 10deg": [(10, 0, 1.0)],
              "east-west 10deg": [(10, -90, 0.5), (10, 90, 0.5)]}


# Load profiles copied from phase1/loss-model/pv_cap_losses.js (4 Nov 2026). PVGIS times are UTC.
def school_load_kw(t):
    """15 kW on weekdays 07:00-15:00 UTC except in August; 1.5 kW otherwise."""
    return 15.0 if t.weekday() < 5 and t.month != 8 and 7 <= t.hour < 15 else 1.5


def commercial_load_kw(t):
    """50 kW on weekdays 07:00-17:00 UTC; 5 kW otherwise."""
    return 50.0 if t.weekday() < 5 and 7 <= t.hour < 17 else 5.0


def home_load_kw(t):
    """0.3 kW 07:00-19:00 UTC; 0.2 kW otherwise (rough baseload)."""
    return 0.3 if 7 <= t.hour < 19 else 0.2


def no_load(t):
    return 0.0


# Panel (DC) size of the commercial roof. The original script took DC and AC sizes as arguments and
# didn't record the commercial DC size; the 230 kW figure is its AC (inverter) rating.
# Calibrated 14 Dec 2026 with --calibrate-commercial: 280 kWp reproduces the original's 18-25 MWh
# (gives 18.8-26.7 MWh, south 35deg), and with it every other case matches the original within rounding.
COMMERCIAL_DC_KWP = 280

# name: (panel kWp, inverter AC kW, export limit kW, load profile)
def cases(commercial_dc):
    return {
        "School 50 kWp, zero export": (50, 50, 0, school_load_kw),
        "School 50 kWp, limited to 25 kW": (50, 50, 25, school_load_kw),
        "Commercial 230 kW, limited to 50%": (commercial_dc, 230, 115, commercial_load_kw),
        "Commercial 230 kW, limited to 75%": (commercial_dc, 230, 172.5, commercial_load_kw),
        "Home 6 kWp at 3.68 kW, with load": (6, 6, 3.68, home_load_kw),
        "Home 6 kWp at 3.68 kW, no load": (6, 6, 3.68, no_load),
        "Home 10 kWp at 3.68 kW, no load": (10, 10, 3.68, no_load),
        "Home 6 kWp at 1.5 kW, with load": (6, 6, 1.5, home_load_kw),
    }


def fetch(lat, lon, tilt, aspect):
    url = API.format(lat=lat, lon=lon, tilt=tilt, aspect=aspect)
    with urllib.request.urlopen(url, timeout=120) as r:
        return json.load(r)


def hourly(data):
    """[(datetime, W per kWp)] from a PVGIS seriescalc JSON response."""
    return [(datetime.strptime(h["time"], "%Y%m%d:%H%M"), h["P"]) for h in data["outputs"]["hourly"]]


def combine(parts):
    """Weighted sum of several orientations' hourly series (e.g. east-west)."""
    out = None
    for series, w in parts:
        if out is None:
            out = [(t, p * w) for t, p in series]
        else:
            out = [(t, p + q * w) for (t, p), (_, q) in zip(out, series)]
    return out


def losses(series, kwp, ac_kw, cap_kw, load):
    years = len({t.year for t, _ in series})
    lost = gen = 0.0
    for t, w_per_kwp in series:
        p = min(w_per_kwp * kwp / 1000, ac_kw)
        gen += p
        lost += max(0.0, p - load(t) - cap_kw)
    return lost / years, gen / years  # kWh a year


def report(series_by_label, commercial_dc=COMMERCIAL_DC_KWP):
    for case, (kwp, ac, cap, load) in cases(commercial_dc).items():
        vals = []
        for label, series in series_by_label.items():
            lost, gen = losses(series, kwp, ac, cap, load)
            vals.append((label, lost, gen))
        lo = min(v[1] for v in vals)
        hi = max(v[1] for v in vals)
        unit, div = ("MWh", 1000) if hi >= 1000 else ("kWh", 1)
        detail = ", ".join(f"{l}: {x / div:,.1f} ({100 * x / g:.0f}% of output)" for l, x, g in vals)
        print(f"{case:38s} {lo / div:,.1f}-{hi / div:,.1f} {unit} a year   [{detail}]")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pvgis-json", help="saved PVGIS seriescalc response (single orientation)")
    ap.add_argument("--commercial-dc", type=float, default=COMMERCIAL_DC_KWP,
                    help="panel size of the 230 kW commercial roof, kWp")
    ap.add_argument("--calibrate-commercial", action="store_true",
                    help="show the commercial loss (south 35deg, limited to 50%%) for a range of panel sizes")
    a = ap.parse_args()
    if a.calibrate_commercial:
        by_site = {s: hourly(fetch(lat, lon, 35, 0)) for s, (lat, lon) in SITES.items()}
        print("Original model: 18-25 MWh a year (Leeds-Cardiff). Pick the panel size that matches.")
        for dc in range(230, 361, 10):
            vals = [losses(ser, dc, 230, 115, commercial_load_kw)[0] / 1000 for ser in by_site.values()]
            print(f"  {dc} kWp on a 230 kW inverter: {min(vals):.1f}-{max(vals):.1f} MWh a year")
        return
    if a.pvgis_json:
        with open(a.pvgis_json) as f:
            report({"saved": hourly(json.load(f))}, a.commercial_dc)
        return
    for geom, parts in GEOMETRIES.items():
        print(f"\n== {geom} ==")
        by_site = {}
        for site, (lat, lon) in SITES.items():
            by_site[site] = combine([(hourly(fetch(lat, lon, tilt, az)), w) for tilt, az, w in parts])
        report(by_site, a.commercial_dc)


if __name__ == "__main__":
    main()
