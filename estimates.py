#!/usr/bin/env python3
"""Reproduce every estimate in the software.energy post on dynamic operating envelopes (DOEs).

Standard library only. Run:  python3 estimates.py
Each input has a low and high value, a source or the word ASSUMPTION, and is used once.
Change an input below and rerun to see how the outputs move.
Written 14 Dec 2026. All outputs are estimates.
"""
from dataclasses import dataclass


@dataclass
class R:
    lo: float
    hi: float

    def __mul__(self, o):
        o = o if isinstance(o, R) else R(o, o)
        return R(self.lo * o.lo, self.hi * o.hi)

    __rmul__ = __mul__

    def __add__(self, o):
        o = o if isinstance(o, R) else R(o, o)
        return R(self.lo + o.lo, self.hi + o.hi)

    __radd__ = __add__

    def fmt(self, unit, nd=2):
        return f"{self.lo:,.{nd}f}–{self.hi:,.{nd}f} {unit}"


# ---------------------------------------------------------------- inputs
# Solar installation rate, systems under 50 kW, GW a year.
# Solar Power Portal: over 1 GW of home solar in the 12 months to Aug 2026;
# pv magazine (26 Mar 2026): systems of 10 kW or less grew 0.9 GW in a year.
SMALL_GW_PER_YEAR = R(1.0, 1.2)

# Share of those above the 3.68 kW G98 connect-and-notify size. ASSUMPTION [unmeasured].
SHARE_ABOVE_G98 = R(0.4, 0.6)
# Share of those given an imposed export limit. ASSUMPTION [unmeasured].
SHARE_IMPOSED = R(0.1, 0.2)
# Years from Oct 2026 to end of 2030.
YEARS_TO_2030 = 4.25
# Energy lost per kW of panels a year on a limited home system, kWh.
# From the PVGIS loss model (loss_model.py): 6 kWp at 3.68 kW ~18-48 kWh/kWp,
# 10 kWp at 3.68 kW ~190-250, 6 kWp at 1.5 kW ~280-330. Range chosen to span typical cases.
LOSS_KWH_PER_KWP = R(50, 200)

# Export shortfall (generating capacity minus export capacity) on connected solar-only
# 50 kW-1 MW sites, MW: NGED 71.6, Northern Powergrid 12.5, Electricity North West 30.2.
# From register_shares.py on each register.
SHORTFALL_MW_3_DNOS = 71.6 + 12.5 + 30.2
# Scale to Great Britain: those three serve roughly 14 million of about 30 million
# connections (Ofgem RIIO-ED1 infographic; ENWL company overview). ASSUMPTION: losses scale with customers.
GB_SCALE = 2.0
# Loss per MW of shortfall, MWh a year, from loss_model.py (run 14 Dec 2026):
# part-limited roofs 45-232 (280 kWp roof on a 230 kW inverter, limited to 115 kW, loses 5.2-26.7 MWh
# across roof directions and sites), zero export 420-640 (50 kWp school loses 20.9-31.9 MWh).
LOSS_MWH_PER_MW_PART = R(45, 232)
LOSS_MWH_PER_MW_ZERO = R(420, 640)
# Share of shortfall at zero export. ASSUMPTION.
ZERO_SHARE = R(0.0, 0.1)

# Rooftop additions 2027-2035: 9 years of small systems plus larger roofs.
YEARS_2027_2035 = 9
LARGER_ROOFS_GW = R(1.0, 2.0)  # 50 kW-1 MW roofs over the period. ASSUMPTION.
# Share of new solar landing on streets that fill up. ASSUMPTION, anchored on the registers:
# 15-43% of larger roofs connected since 2020 got limited export.
SHARE_ON_FULL_STREETS = R(0.2, 0.4)
# Extra solar a DOE lets through on those streets, as a multiple of what they take now, minus one.
# Australia-wide assessment: +98-118% exported energy vs a fixed 1.5 kW limit (Barzegar et al.,
# Applied Energy 2026). Used as "roughly double", i.e. +100%. Weakest input: GB fixed limits are
# often higher than 1.5 kW, so the real uplift is probably lower.
DOE_UPLIFT = 1.0

# Output per kW of panels a year, kWh: UK solar load factor 9.2% (2024) to 11.1% (2025), DUKES 2026 ch.6.
YIELD_KWH_PER_KW = R(0.092 * 8760, 0.111 * 8760)  # 806-972
# Marginal emissions, kgCO2/kWh: Imperial College finds 0.35-0.41 in southern England and South Wales
# (July 2025 data). 0.2 is an ASSUMPTION for a cleaner grid in the 2030s; 0.38 high.
MEF_KG_PER_KWH = R(0.20, 0.38)
# Gas burned per kWh of electricity: UK CCGT efficiency 49% (DESNZ via Statista, 2022).
GAS_PER_ELEC = 1 / 0.49
# Lower bound if held-back solar is built with a fixed limit: share of output lost.
# loss_model.py: 2-9% for a roof limited to half its capacity, ~53-61% at zero export.
LOST_SHARE_IF_LIMITED = R(0.02, 0.60)

# Typical household electricity use, kWh a year: Ofgem's medium TDCV from 1 July 2026
# (Summary of changes to energy price cap, 1 July to 30 September 2026).
HOME_USE_KWH = 2500
# UK solar generation in 2025, TWh: DUKES 2026, chapter 6.
SOLAR_2025_TWH = 20.1

# Unit conversions for plain-English comparisons. ASSUMPTIONS.
HOME_KW = 4.0                 # typical home system
HOME_KWH_PER_KW = 850         # conservative yield for a home system
GAS_KWH_PER_M3 = 11.0         # gross calorific value of natural gas, approx.
LNG_CARGO_TWH = 1.0           # one standard LNG cargo, approx.


def main():
    print("2025 SOLAR GENERATION")
    print(f"  {SOLAR_2025_TWH} TWh = yearly use of {SOLAR_2025_TWH * 1e9 / HOME_USE_KWH / 1e6:.1f} million typical homes"
          f" at {HOME_USE_KWH:,} kWh each\n")
    print("TODAY: energy wasted by fixed limits, a year (to 2030)")
    small_gw = SMALL_GW_PER_YEAR * SHARE_ABOVE_G98 * SHARE_IMPOSED * YEARS_TO_2030
    small_gwh = small_gw * LOSS_KWH_PER_KWP  # GW x kWh/kW = GWh
    gb_shortfall = SHORTFALL_MW_3_DNOS * GB_SCALE
    per_mw = R(LOSS_MWH_PER_MW_PART.lo * (1 - ZERO_SHARE.lo) + LOSS_MWH_PER_MW_ZERO.lo * ZERO_SHARE.lo,
               LOSS_MWH_PER_MW_PART.hi * (1 - ZERO_SHARE.hi) + LOSS_MWH_PER_MW_ZERO.hi * ZERO_SHARE.hi)
    large_gwh = per_mw * gb_shortfall * (1 / 1000)
    today_twh = (small_gwh + large_gwh) * (1 / 1000)
    print(f"  systems under 50 kW with imposed limits by 2030: {small_gw.fmt('GW')}")
    print(f"  ... losing {small_gwh.fmt('GWh a year', 0)}")
    print(f"  50 kW-1 MW shortfall, GB: {gb_shortfall:.0f} MW, losing {large_gwh.fmt('GWh a year', 0)}")
    print(f"  total: {today_twh.fmt('TWh a year')}")
    print(f"  CO2: {(today_twh * MEF_KG_PER_KWH * 1000).fmt('ktCO2 a year', 0)}")
    print(f"  gas: {(today_twh * GAS_PER_ELEC).fmt('TWh a year')}")
    homes = today_twh * (1e9 / (HOME_KW * HOME_KWH_PER_KW))
    print(f"  = annual output of {homes.fmt('4 kW home systems', 0)} (not used in the post)")

    print("\n2035 WITHOUT DOEs: solar held back, shrunk or delayed (upper bound)")
    additions = SMALL_GW_PER_YEAR * YEARS_2027_2035 + LARGER_ROOFS_GW
    extra_gw = additions * SHARE_ON_FULL_STREETS * DOE_UPLIFT
    twh = extra_gw * YIELD_KWH_PER_KW * (1 / 1000)
    print(f"  rooftop additions 2027-35: {additions.fmt('GW', 1)}")
    print(f"  held back: {extra_gw.fmt('GW', 1)}  (= {(extra_gw * (1e6 / HOME_KW)).fmt('home rooftops at 4 kW each', 0)}; not used in the post)")
    print(f"  output: {twh.fmt('TWh a year', 1)}"
          f" = yearly use of {(twh * (1e9 / HOME_USE_KWH)).fmt('typical homes', 0)}")
    print(f"  gas: {(twh * GAS_PER_ELEC).fmt('TWh a year', 1)}"
          f" = {(twh * GAS_PER_ELEC * (1e9 / GAS_KWH_PER_M3 / 1e6)).fmt('million m3', 0)}"
          f" = {(twh * GAS_PER_ELEC * (1 / LNG_CARGO_TWH)).fmt('LNG cargoes', 1)}")
    print(f"  CO2: {(twh * MEF_KG_PER_KWH).fmt('MtCO2 a year', 2)}")
    lower = twh * LOST_SHARE_IF_LIMITED
    print(f"  lower bound if built with a fixed limit instead: {lower.fmt('TWh a year', 2)},"
          f" {(lower * MEF_KG_PER_KWH).fmt('MtCO2 a year', 3)}")

    print("\nCENTRAL CASE (midpoints)")
    mid = lambda r: (r.lo + r.hi) / 2
    c_gw = mid(additions) * mid(SHARE_ON_FULL_STREETS) * DOE_UPLIFT
    c_twh = c_gw * 900 / 1000
    print(f"  {c_gw:.1f} GW, {c_twh:.1f} TWh at 900 kWh/kW, {c_twh * GAS_PER_ELEC:.1f} TWh gas,"
          f" {c_twh * 0.35:.2f} MtCO2 at 0.35 kg/kWh")


if __name__ == "__main__":
    main()
