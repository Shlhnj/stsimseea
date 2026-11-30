# SEEA-Sim (`stsimseea`)

[![Static Badge](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.24619871-purple)](https://doi.org/10.5281/zenodo.24619871)
![GitHub Release](https://img.shields.io/github/v/release/Shlhnj/stsimseea?color=fff000)
![GitHub License](https://img.shields.io/github/license/Shlhnj/stsimseea)
![GitHub repo size](https://img.shields.io/github/repo-size/Shlhnj/stsimseea)

A SyncroSim add-on that turns ST-Sim output into [SEEA Ecosystem Accounting (UN 2024)](https://seea.un.org/en/methodology/ecosystem-accounting) tables. It runs after ST-Sim in the same scenario, so every scenario and iteration gets its own set of accounts.

Version 1.1.0. It is written for **SyncroSim 3.1.14+ and ST-Sim 4.5.4** and has been run in SyncroSim Studio 3.2.0 with ST-Sim 4.5.4. The accounting is done in this package; it no longer depends on `strategicc`.

## What it produces

| Output datasheet | SEEA EA table | Built from |
|---|---|---|
| Extent Account | Ecosystem extent account (Table 4.1 / AI.2: opening, managed/unmanaged additions and reductions, closing) | `stsim_OutputStratumState`, `stsim_OutputStratumTransitionState` |
| Ecosystem Type Change Matrix | Ecosystem type change matrix (AI.3) | `stsim_OutputStratumTransitionState` |
| Carbon Stock Account | Physical carbon stock account (Table 13.3: expansions, contractions, reclassifications, catastrophic losses, net carbon balance) | `stsim_OutputStock`, `stsim_OutputFlow` |
| Carbon Stock Changes by Process | Carbon stock changes by process (sequestration, emissions, export, burial, conversion) by pool and ecosystem type | `stsim_OutputStock`, `stsim_OutputFlow` |
| Carbon Flow Account | Carbon flows by category (sequestration, emissions, export, burial) | `stsim_OutputFlow` |
| Physical Supply | Physical ecosystem service supply by ecosystem type, per year | area, stock or flow output x coefficient |
| Monetary Supply | Monetary ecosystem service supply, per year | physical supply x price |
| Monetary Asset Account | Monetary ecosystem asset account (Table 10.1 / AI.11, NPV of service flows) | extent account + monetary supply |
| Ecosystem Value by Year | Service value and asset value (NPV) per ecosystem type and year, for the Charts tab | monetary supply |
| Value Maps | GeoTIFFs of service value per area unit per year and asset value per area unit, at every accounting period boundary (opening and closing years; with one period per year, every year), for the Maps tab | ST-Sim state-class maps (`stsim_OutputSpatialState`) + ecosystem value by year |
| SEEA-Sim Workbook | Excel workbook with the accounts in the UN table layout (sub-headers, ecosystem types as columns, totals, change-matrix margins) | all of the above |
| Reconciliation Checks | none (quality control) | all of the above |

All outputs are per iteration. Accounts are reported per accounting period, optionally per primary stratum (used as the ecosystem accounting area).

**Sign convention (as in the UN tables):** in the extent account and the carbon stock account, additions and reductions are both positive and Net change = additions − reductions (Table 4.1 / AI.2, Table 13.3). In the monetary asset account, decreases are negative and Net change = sum of the change entries (Table 10.1 / AI.11). In every account Net change = Closing − Opening. Entry names follow the UN wording, with the sub-header as prefix (e.g. "Additions to extent: Managed expansions"), and rows are stored in UN order.

**Run Log:** SEEA-Sim writes its progress, the reconciliation results and any warnings to the scenario's Run Log.

## Install

1. In SyncroSim Studio: **File > Local Packages > Install from File**, and choose `stsimseea-1-1-0.ssimpkg` (from the release, or build it with `python build_ssimpkg.py`, which writes it to `dist/`).
2. The transformer runs in its own conda environment, `stsimseea.yml` (pandas, numpy, pysyncrosim, rasterio, openpyxl). Turn on conda in **File > Settings > Conda** if it isn't already, and turn on **Use conda** in the library (**Library properties > System > Options > General**). Without it the accounts are still made, but not the workbook or the value maps.
3. In the library, add `stsimseea` to the library's packages.

## Run it

1. Scenario **Pipeline**: stage 1 `stsim_Runtime`, stage 2 `stsimseea_Main`.
2. ST-Sim output options the accounts need:
   - **Tabular > State classes**: on, every timestep (at least the opening and closing year of each period and the year after each of them).
   - **Tabular > Transitions by state class**: on, every **1** timestep. The extent account is built from it; the transformer stops with a message if it's off.
   - **Stock-Flow > Summary stocks and flows**: on, every timestep, with From/To stock types and state classes not omitted (only needed for the carbon accounts and stock- or flow-based services).
   - **Spatial > State classes**: on at every opening and closing year of the accounting periods (or every timestep), only needed for the value maps.
3. Fill in the SEEA-Sim datasheets (below) and run.

## Inputs

**Project:** *Ecosystem Service*: name, type (provisioning, regulating, cultural), physical units.

**Scenario** (under *SEEA-Sim*):

| Datasheet | What to enter |
|---|---|
| Options | Report by primary stratum (yes/no), currency label, write value maps (yes/no, default yes), annual accounts (yes/no, default no) |
| Accounting Periods (custom) | Opening and closing timestep of each custom period (e.g. a 5-year plan review). Empty and annual accounts off = whole run as one period |
| Transition Type Classification | Each transition type as Managed, Unmanaged or Catastrophic. Unlisted types count as Unmanaged (logged). Catastrophic counts as unmanaged in the extent account and as catastrophic losses in the asset account |
| Carbon Stock Groups | Stock groups and their role: Ecosystem pool, Atmosphere, Water, Long-term burial, Other external. Pools must not overlap (list AGB, BGB, Soil, not also a Total group) |
| Carbon Flow Groups | Flow groups that together hold every carbon flow exactly once. `stsim_OutputFlow` repeats a flow for every group it belongs to, so overlapping groups would double count; the transformer stops if it finds overlap. Empty = use ST-Sim's automatic per-type groups |
| Service Supply Rules | Service, optional stratum and state class, basis (Area, Stock group or Flow group), coefficient. Area: coefficient per area unit per year. Flow group: e.g. sequestration flow x 44/12 for t CO2 |
| Service Prices | Price per physical unit; optional timestep (applies from that year on) |
| Asset Valuation | Discount rate and asset life in years (`AssetLifeYears`); a row with no state class is the default |
| Condition Change | Optional. Change in the condition index per state class (optionally per period). Decides whether a volume change is enhancement/degradation or a reappraisal |

## How the accounts are calculated

- **Period timing.** A period (o, c) uses state at the end of timestep o (opening) and c (closing), and the transitions and flows of timesteps o+1 to c.
- **Extent.** Additions and reductions are summed from transitions by state class, split by the transition type's classification. The check reports any area change not explained by recorded transitions (should be 0).
- **Change matrix.** Off-diagonal cells are gross transitions over the period's timesteps; the diagonal is opening area minus all that left. Rows sum to opening and columns to closing extent. A cell that changes more than once (A to B to A) is counted in every move, so this is a gross-flow matrix, not a map-to-map comparison. For the validation maps (2020, 2022), compare spatial outputs separately.
- **Carbon.** Each stock type gets the role of its group (from `stsim_StockTypeGroupMembership`). Flows into pools from the atmosphere are sequestration; pool-to-atmosphere flows are emissions, split into conversion/disturbance (flows with a transition type) and respiration/decomposition (ongoing flows); pool to water is export; pool to burial is long-term burial; pool to pool is an internal transfer. Flows are attributed to the class they came from. Stock that moves with converted cells appears as *Change from ecosystem conversion*; it cancels over all classes, which the checks confirm.
- **Services.** Supply starts in the run's second timestep (the first is the initial condition and has no flows).
- **Asset account** (SEEA EA ch. 10 and Annex 10.1). For each class and service, value = P x u x a: area a, supply per area unit u, and P = price x annuity(r, L), i.e. current flows are assumed to continue for the asset life. As in Annex 10.1 (V_t sums flows from year t+1), the value at a date uses the supply per area expected in the next year: opening uses year o+1 supply per area at year o prices, closing uses year c+1 supply per area at year c prices, so each closing equals the next period's opening. Run the model one year past the last closing year; otherwise that closing falls back to year c supply (a message is logged). The change is split exactly into area, volume and price effects with the symmetric weights of Annex 10.1. The area effect goes to conversions (additions, reductions), catastrophic losses and unexplained change, following the extent account. The volume effect goes to enhancement, degradation or upward/downward reappraisals, using the condition change (no condition data: gains are enhancement, losses degradation). The price effect is revaluation.

## Checked against the UN SEEALand example

`tests/test_seealand.py` rebuilds the UN stylised example (SEEA EA online supplement, version 1, September 2021) as ST-Sim-shaped output and compares SEEA-Sim's tables with the workbook:

- extent account, change matrix and monetary supply: match exactly;
- monetary asset account: opening value, closing value and net change match for all six ecosystem types, and every entry matches once three errors in the workbook are corrected:
  1. Lake recreation: the decomposition tab reads the expected flows from the price cells (`'NPV by ET'!D32/E32`, 5 and 5) instead of the visit cells (4,800 and 5,000), so 43,098 of volume gain is booked as revaluation;
  2. Seagrass fish: the opening expected flow is typed in as 20 (cell I193) instead of linking 6, which creates an offsetting −142,397 volume and +150,155 price effect;
  3. Cropland: volume and condition both rise (+0.0034), which the workbook's own decision table classes as enhancement, but it is booked as an upward reappraisal.

The test documents each correction with the cell references, and also checks that SEEA-Sim reproduces the published values wherever these errors don't apply.

## Files

```
build_ssimpkg.py       bundles src/ into dist/stsimseea-<version>.ssimpkg
src/package.xml        datasheets, transformer, layout
src/transformer.py     reads ST-Sim output, calls the core, saves results
src/seea_accounts.py   accounting core (pandas only, no SyncroSim needed)
src/seea_outputs.py    Excel workbook in the UN table layout, and value maps
src/stsimseea.yml      conda environment
tests/test_accounts.py synthetic ST-Sim-like run; checks every account reconciles
tests/test_seealand.py comparison with the UN SEEALand stylised example (values and workbook layout)
tests/test_package_xml.py  structure of src/package.xml
tests/test_value_maps.py   state-class codes for the maps, and maps that add up to the asset values
examples/demak/        worked example: input tables for the JEM Demak model + loader script (see examples/README.md)
```

Run the tests with `python -m pytest tests -q`.

## Yearly accounts

Every account is compiled per accounting period. Turn on **Options > Annual accounts** to add one period per year (t to t+1) to the custom periods of **Accounting Periods (custom)**. The annual series stops one year before the run ends (a run to 2032 gives annual periods up to 2030-2031), because a closing value uses the flows of the following year; the last annual closing then equals the closing of a custom period ending in the same year. One run then gives both: the workbook shows the custom periods in the main sheets (Extent account, Change matrix, Carbon stock account, Supply, Asset account) and the yearly ones in the same sheets marked "(annual)". With the custom table empty, the yearly accounts use the main sheets. The value maps follow every period boundary, so annual accounts give one map per year. Asset value maps and the Ecosystem Value by Year table use the same rule as the asset account (supply per area of the next year at this year's prices), so the asset value of a year equals the closing of the period ending there and the opening of the period starting there. The service value map of the first year, which has no flows of its own, uses the next year's.

## Changes in 1.1.0

- New option **Annual accounts** (Options): one accounting period per year of the run (up to the year before the last, so every annual closing is valued with next-year flows), in addition to the custom periods of Accounting Periods, which is now labelled "(custom)". The workbook puts the annual accounts in "(annual)" sheets next to the custom-period sheets.
- Schema change (new Options column), applied by `src/updates/update-1.1.xml` through SyncroSim's XML update provider. To move a library made with 1.0.x: install 1.1.0, open the library, go to **Library properties > Packages**, select stsimseea, click **Change...**, choose 1.1.0 and confirm. Studio restarts; open the library again and click **Apply** in the Update Library dialog. The update cannot be undone, so back up the library first. New libraries made with 1.1.0 need no update.

## Changes in 1.0.5

- Closing values follow SEEA EA Annex 10.1: they use the supply per area of year c+1 (as openings use o+1), so a period's closing equals the next period's opening. Before, closings used year c supply and differed slightly from the next opening. Run one year past the last closing year to use this for the final closing.
- Ecosystem Value by Year (and the asset value maps) use the same rule, so they match the asset account's opening and closing values; the service value of the first simulated year is left empty (no flows).
- Value maps at every accounting period boundary (opening and closing years) instead of closing years only, so yearly periods give yearly maps and the first opening year is mapped too. No schema change: libraries made with 1.0.4 keep working.

## Changes in 1.0.4

- UN table layout: entry names in UN wording, rows in UN order, UN sign conventions (see above); new Carbon Stock Account (Table 13.3); the earlier process view is now *Carbon Stock Changes by Process*.
- New outputs: Ecosystem Value by Year (with charts), Value Maps (with a map layout), SEEA-Sim Workbook; progress and warnings in the Run Log.
- Value maps read the state-class codes from the project datasheet `stsim_StateClass` (reading it through the scenario can return an empty table), falling back to the library file.
- package.xml: the transformer lists its datasheets by name and type only (an earlier 1.0.4 build had full definitions pasted there and would not install).
- SyncroSim stores imported CSV rows in reverse order, so results are handed over reversed to keep the UN row order.
- Conda environment adds rasterio and openpyxl (`condaEnvVersion` 3).
- Example loader (`examples/demak/add_seeasim.py`): `add_packages` is called with lists, because pysyncrosim 2.2 splits a version string into characters.
- Libraries made with an earlier SEEA-Sim version are not migrated (patch versions run no schema update); rebuild them.


## Not yet included

Condition accounts (only the condition change is used, as an input) and use tables (who receives each service).

## Licence

MIT
