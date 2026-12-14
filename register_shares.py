#!/usr/bin/env python3
"""Share of solar sites with export capacity below generating capacity, from an embedded capacity register.

Results on the NGED register in data/ (last_updated 9 December 2026), connected solar-only sites
of 50 kW-1 MW:
  2015 and before 61/990, 2016-19 52/262, 2020-22 98/318, 2023-24 244/739, 2025-26 206/758;
  since 2020 549/1,819 (30.2%).
Register links are in README.md, under "Sources".

Usage:
  python3 register_shares.py data/nged_ecr_aug_2026.csv
  python3 register_shares.py enwl_under_1mw.csv --capacity-col "Energy Source & Energy Conversion Technology 1 - Registered Capacity (MW)"

Method:
  - connected sites only (status contains "connected" and not "accepted"/"offer");
  - solar as energy source 1, and no other energy source and no storage (solar-only);
  - generating capacity 0.05 MW <= c < 1 MW;
  - export capacity read in MVA first where present (NGED's MW column is kVA x 0.95, a power-factor
    artefact), else MW; sites with export > 1.5 x capacity dropped as data errors;
  - limited = export / capacity < 0.949; strictly limited < 0.8; zero export = 0.
Column names differ by operator, so columns are found by keywords; the ones used are printed.
Override any of them with --status-col, --source1-col, --capacity-col, --export-mva-col,
--export-mw-col, --date-col. Standard library only.
"""
import argparse
import csv
import re
import sys
from datetime import datetime

MISSING = re.compile(r"^\s*$|^\s*(n/?a|none|null|-|data not applicable|not applicable)\s*$", re.I)
PERIODS = [("2015 and before", 0, 2015), ("2016-19", 2016, 2019), ("2020-22", 2020, 2022),
           ("2023-24", 2023, 2024), ("2025-26", 2025, 2026)]


def blank(v):
    return v is None or bool(MISSING.match(str(v)))


def num(v):
    if blank(v):
        return None
    try:
        return float(str(v).replace(",", "").strip())
    except ValueError:
        return None


def year(v):
    if blank(v):
        return None
    s = str(v).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d/%m/%y", "%Y/%m/%d", "%d-%m-%Y", "%Y-%m-%dT%H:%M:%S", "%d %b %Y"):
        try:
            return datetime.strptime(s[:len(datetime.now().strftime(fmt))] if "T" in fmt else s, fmt).year
        except ValueError:
            pass
    m = re.search(r"(19|20)\d\d", s)
    return int(m.group(0)) if m else None


def norm(h):
    """Lower case, underscores as spaces, single spaces: 'Energy_Source_1' -> 'energy source 1'."""
    return re.sub(r"\s+", " ", h.lower().replace("_", " ")).strip()


def find_col(headers, must, avoid=(), override=None):
    if override:
        if override not in headers:
            sys.exit(f"Column not found: {override!r}")
        return override
    for h in headers:
        hl = norm(h)
        if all(k in hl for k in must) and not any(a in hl for a in avoid):
            return h
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    for name in ("status", "source1", "capacity", "export-mva", "export-mw", "date"):
        ap.add_argument(f"--{name}-col")
    ap.add_argument("--min-mw", type=float, default=0.05)
    ap.add_argument("--max-mw", type=float, default=1.0)
    ap.add_argument("--threshold", type=float, default=0.949)
    a = ap.parse_args()

    with open(a.csv, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        sys.exit("No rows.")
    hs = list(rows[0].keys())

    col = {
        "status": find_col(hs, ["status"], override=a.status_col),
        "source1": find_col(hs, ["energy source", "1"], avoid=["capacity", "technology", "storage"], override=a.source1_col),
        "capacity": find_col(hs, ["registered capacity"], avoid=["technology", "source", "storage", "accepted"], override=a.capacity_col),
        "export_mva": find_col(hs, ["export", "capacity", "mva"], avoid=["change"], override=a.export_mva_col),
        "export_mw": find_col(hs, ["export", "capacity", "mw"], avoid=["change", "mva", "mwh"], override=a.export_mw_col),
        "date": find_col(hs, ["date", "connect"], override=a.date_col),
    }
    other_sources = [h for h in hs if re.search(r"energy source\s*[2-9]", norm(h)) and "capacity" not in norm(h)]
    storage = [h for h in hs if "storage" in norm(h) and "mw" in norm(h)]
    print("Columns used:")
    for k, v in col.items():
        print(f"  {k:11s} {v!r}")
    print(f"  other energy sources: {other_sources}")
    print(f"  storage: {storage}\n")
    missing = [k for k in ("status", "source1", "capacity", "date") if not col[k]]
    if missing:
        print("All columns in this file:")
        for h in hs:
            print(f"  {h}")
        sys.exit(f"\nCouldn't find: {', '.join(missing)}. Pass the right name with --<name>-col, "
                 f"e.g. --source1-col 'energy_source_1'.")
    if not (col["export_mva"] or col["export_mw"]):
        sys.exit("Couldn't find an export capacity column: pass --export-mva-col or --export-mw-col")

    sites, dropped = [], 0
    for r in rows:
        st = (r.get(col["status"]) or "").lower()
        if "connected" not in st or "accepted" in st or "offer" in st:
            continue
        if "solar" not in (r.get(col["source1"]) or "").lower():
            continue
        if any(not blank(r.get(h)) and "solar" not in str(r.get(h)).lower() for h in other_sources):
            continue
        if any((num(r.get(h)) or 0) > 0 for h in storage):
            continue
        cap = num(r.get(col["capacity"]))
        if cap is None or not (a.min_mw <= cap < a.max_mw):
            continue
        exp = num(r.get(col["export_mva"])) if col["export_mva"] else None
        if exp is None and col["export_mw"]:
            exp = num(r.get(col["export_mw"]))
        if exp is None:
            continue
        if exp > 1.5 * cap:
            dropped += 1
            continue
        sites.append({"cap": cap, "exp": exp, "year": year(r.get(col["date"]))})

    def summary(label, ss):
        n = len(ss)
        lim = [s for s in ss if s["exp"] / s["cap"] < a.threshold]
        strict = sum(1 for s in ss if s["exp"] / s["cap"] < 0.8)
        zero = sum(1 for s in ss if s["exp"] == 0)
        short = sum(s["cap"] - s["exp"] for s in lim)
        pct = 100 * len(lim) / n if n else 0
        print(f"{label:18s} {len(lim):5d} / {n:5d}  {pct:5.1f}%   strictly <80%: {strict:4d}   zero: {zero:3d}"
              f"   shortfall: {short:6.1f} MW")

    print(f"Connected solar-only sites {a.min_mw}-{a.max_mw} MW with data: {len(sites)}"
          f" (dropped {dropped} with export > 1.5 x capacity)\n")
    print(f"{'period':18s} limited / sites")
    summary("all", sites)
    for name, lo, hi in PERIODS:
        summary(name, [s for s in sites if s["year"] is not None and lo <= s["year"] <= hi])
    summary("since 2020", [s for s in sites if s["year"] is not None and s["year"] >= 2020])
    nodate = sum(1 for s in sites if s["year"] is None)
    if nodate:
        print(f"\n{nodate} sites have no connection date and are only in 'all'.")


if __name__ == "__main__":
    main()
