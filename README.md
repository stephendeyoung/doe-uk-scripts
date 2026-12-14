# Solar export limit calculations

These scripts estimate how much rooftop solar fixed export limits hold back in Great Britain, and how much more dynamic operating envelopes (DOEs) could let through. They use Python 3 and the standard library only, so nothing needs installing.

| Script | Calculates | Needs |
|---|---|---|
| `estimates.py` | 2025's 20.1 TWh as homes supplied (about 8 million); today's waste (0.02–0.2 TWh, 4–70 ktCO₂), the 2–5 GW held back by 2035, its output, gas and CO₂, and the lower bound | Nothing; runs offline |
| `register_shares.py` | The share of solar sites with limited export in an operator's register: NGED 61/990 in 2015 and before and 549/1,819 since 2020. Electricity North West's 30/60 in 2025–26 comes from the original analysis and hasn't been rerun with this script yet | A register CSV. NGED's is in `data/`; the others are linked under "Sources" (Electricity North West's needs a sign-in) |
| `loss_model.py` | Energy lost on limited roofs: the school roof (21–32 MWh) and the loss-per-kW inputs used in `estimates.py` | Internet access to PVGIS |

## How the 2–5 GW estimate is built

Every number comes from `estimates.py`.

1. **Rooftop solar added from 2027 to 2035.**
   - Systems under 50 kW are going in at about 1.0–1.2 GW a year ([Solar Power Portal](https://www.solarpowerportal.co.uk/solar-installations/uk-installs-record-291-000-new-solar-pv-installations-in-12-month-period); [pv magazine](https://www.pv-magazine.com/2026/03/26/uk-solar-deployment-hits-22-gw-as-more-large-projects-commissioned)). Over nine years that is 9–11 GW.
   - Add 1–2 GW of 50 kW–1 MW roofs (an assumption): 10–13 GW in all.
2. **Share landing on streets that fill up: 20–40%.**
   - This is an assumption.
   - It is anchored on the registers, where 15–43% of 50 kW–1 MW solar sites connected since 2020 have limited export.
3. **What DOEs let through on those streets: roughly double.**
   - An Australia-wide assessment found 98–118% more exported energy than with a fixed 1.5 kW limit ([Barzegar et al., Applied Energy, 2026](https://www.sciencedirect.com/science/article/pii/S030626192600824X)).
   - Fixed limits in Britain are often higher than 1.5 kW, so the real gain is probably lower.
4. **Solar held back without DOEs: 10–13 GW × 20–40% × 1 = 2.0–5.1 GW.** The central case (midpoints) is 3.4 GW.
5. **Output: 806–972 kWh per kW a year,** from the UK solar load factor of 9.2% in 2024 and 11.1% in 2025 ([DUKES 2026, chapter 6](https://assets.publishing.service.gov.uk/media/6a6a27478319ab05f7caa1ce/DUKES_2026_Chapter_6.pdf)). That gives 1.6–5.0 TWh a year.
   - **As homes:** at Ofgem's typical household use of 2,500 kWh a year (medium value from 1 July 2026, [Ofgem](https://www.ofgem.gov.uk/sites/default/files/2026-06/Summary-of-changes-to-energy-price-cap-1-July-to-30-September-2026-revised-TDCV.pdf)), that is 0.64–2.0 million homes, or about 600,000 to 2 million.
6. **Gas: gas power stations run at about 49% efficiency** ([DESNZ via Statista](https://statista.com/statistics/548943/thermal-efficiency-gas-turbine-stations-uk)), so each kWh of electricity takes about 2 kWh of gas. That gives 3.3–10.2 TWh of gas a year.
7. **Carbon: marginal emissions of 0.2–0.38 kgCO₂/kWh.** [Imperial College](https://www.imperial.ac.uk/media/imperial-college/research-centres-and-groups/uk-epics/Machine-Learning-Explains-Negative-Spatial-Marginal-Emissions-Factors-in-Transmission-Constrained-Decarbonising-Power-Systems.pdf) finds 0.35–0.41 in southern England; 0.2 is an assumption for a cleaner grid in the 2030s. That gives 0.3–1.9 MtCO₂ a year.
8. **Why it's an upper bound.**
   - It counts the full output of the held-back solar.
   - If that solar is built with a fixed limit instead, only 2–11% of its output is lost on a roof limited to half its capacity, or about 60% at zero export (`loss_model.py`).
   - Some solar also gets through after network upgrades, and batteries absorb some of the surplus.

## Run

```
python3 estimates.py
python3 register_shares.py data/nged_ecr_aug_2026.csv
python3 loss_model.py
```

`register_shares.py` prints the columns it picked. Column names differ between operators, so check them and override any with `--capacity-col` and similar options. Electricity North West's under-1 MW register has no registered-capacity column, so pass its technology-1 capacity column with `--capacity-col`.

## NGED register

`data/nged_ecr_aug_2026.csv` was downloaded from [NGED's register](https://connecteddata.nationalgrid.co.uk/dataset/55621879-bd56-48d8-8179-36daa38ede99/resource/82a4ae83-77a3-4e7b-9060-8072ed96de9d/download/nged_ecr_aug_2026.csv) on 14 December 2026. Despite the filename, every row has a `last_updated` date of 9 December 2026. NGED replaces the file at the same link, so a new download may give different counts. To check you have the same file, run `sha256sum -c data/SHA256SUMS` from this folder.

On this file, `register_shares.py` gives these counts for connected, solar-only sites of 50 kW to under 1 MW:

| Connected | Limited / sites |
|---|---|
| All years | 664/3,079 (21.6%) |
| 2015 and before | 61/990 (6.2%) |
| 2016–19 | 52/262 (19.8%) |
| 2020–22 | 98/318 (30.8%) |
| 2023–24 | 244/739 (33.0%) |
| 2025–26 | 206/758 (27.2%) |
| **Since 2020** | **549/1,819 (30.2%)** |

Eight sites have no connection date, so they are counted only in "All years".

## Status

- **`estimates.py`:** run and checked.
- **`register_shares.py`:** run on the NGED file in `data/` on 14 December 2026. It hasn't been run on Electricity North West's or Northern Powergrid's registers.
- **`loss_model.py`:** run against PVGIS on 14 December 2026. Its load profiles are copied from the original `phase1/loss-model/pv_cap_losses.js`.
  - **Cases with no on-site load reproduce the original:** a 6 kWp home limited to 3.68 kW loses 194–288 kWh a year, against 190–290 originally.
  - **The commercial roof doesn't reproduce yet.** The original recorded only its 230 kW inverter rating, not its panel size. Run `python3 loss_model.py --calibrate-commercial`, pick the panel size that gives the original 18–25 MWh, and pass it with `--commercial-dc`.
  - Until that's settled, treat the "2–11% of a half-limited roof's output" in step 8 above as provisional.

## Inputs that are assumptions, not measurements

These are labelled `ASSUMPTION` in `estimates.py`. Data from installers or network operators would replace them.

- 40–60% of new systems under 50 kW are bigger than 3.68 kW.
- 10–20% of those are given an imposed export limit.
- 20–40% of new rooftop solar lands on streets that fill up. This is anchored on the 15–43% of larger roofs with limits in the registers.
- **DOEs roughly double what those streets can take. This is the weakest input.** The Australian figure (+98–118%) is measured against a fixed 1.5 kW limit, and fixed limits in Britain are often higher, so the real gain is probably lower.
- 0.2 kgCO₂/kWh as the low case for a cleaner grid.
- 1–2 GW of 50 kW–1 MW roofs added from 2027 to 2035.

## Sources

- **Registers:**
  - [NGED](https://connecteddata.nationalgrid.co.uk/dataset/55621879-bd56-48d8-8179-36daa38ede99/resource/82a4ae83-77a3-4e7b-9060-8072ed96de9d/download/nged_ecr_aug_2026.csv) (CSV download; a copy is in `data/`)
  - Northern Powergrid: [under 1 MW](https://northernpowergrid.opendatasoft.com/explore/dataset/embedded-capacity-register-part-2/) and [1 MW and over](https://northernpowergrid.opendatasoft.com/explore/dataset/embedded-capacity-register/)
  - Electricity North West (sign-in): [under 1 MW](https://electricitynorthwest.opendatasoft.com/explore/dataset/enwl-embedded-capacity-register-1-under-1mw/) and [1 MW and over](https://electricitynorthwest.opendatasoft.com/explore/dataset/enwl-embedded-capacity-register-2-1mw-and-above/)
- **Install rates:**
  - [Solar Power Portal](https://www.solarpowerportal.co.uk/solar-installations/uk-installs-record-291-000-new-solar-pv-installations-in-12-month-period)
  - [pv magazine](https://www.pv-magazine.com/2026/03/26/uk-solar-deployment-hits-22-gw-as-more-large-projects-commissioned)
- **Load factor** (9.2% in 2024, 11.1% in 2025): [DUKES 2026, chapter 6](https://assets.publishing.service.gov.uk/media/6a6a27478319ab05f7caa1ce/DUKES_2026_Chapter_6.pdf)
- **Gas power station efficiency** (49%): [DESNZ via Statista](https://statista.com/statistics/548943/thermal-efficiency-gas-turbine-stations-uk)
- **Marginal emissions** (0.35–0.41 kgCO₂/kWh in southern England): [Imperial College](https://www.imperial.ac.uk/media/imperial-college/research-centres-and-groups/uk-epics/Machine-Learning-Explains-Negative-Spatial-Marginal-Emissions-Factors-in-Transmission-Constrained-Decarbonising-Power-Systems.pdf)
- **Household electricity use** (2,500 kWh a year): [Ofgem](https://www.ofgem.gov.uk/sites/default/files/2026-06/Summary-of-changes-to-energy-price-cap-1-July-to-30-September-2026-revised-TDCV.pdf)
- **DOE uplift:** [Barzegar et al., Applied Energy (2026)](https://www.sciencedirect.com/science/article/pii/S030626192600824X)
- **Customer numbers:**
  - [Ofgem RIIO-ED1 infographic](https://www.ofgem.gov.uk/guidance/infographic-how-ofgems-network-price-control-proposals-riio-ed1-will-affect-you)
  - [Electricity North West](https://www.enwl.co.uk/globalassets/about-us/regulatory-information/documents/business-plan-annexes/individual-sections/section2-companyoverview.pdf)
- **Solar data:** [PVGIS](https://re.jrc.ec.europa.eu/pvg_tools/en/)
