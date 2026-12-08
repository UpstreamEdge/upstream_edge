# Changelog

All notable changes to `upstream-edge` are documented in this file.


## 1.5.0
- New `upstream_edge.obsidian_api`: drive the running Obsidian from Python.
  Run economics (with a price deck sent per run), auto-forecasts and type
  curves, reschedule undeveloped wells, select wells, and read or change
  forecasts and econ models in the database it has open. Turn on *Local API
  for scripts and AI agents* in Obsidian's Settings window. See "The running
  Obsidian" in the README
- Expense and tax segments name their date `start_date`, as price and
  differential segments do. `effective_date` still works in code; DataFrame
  columns carry the new name
- Model, scenario and run settings names ignore letter case and outer
  spaces: `main` is `MAIN`
- `Phase` is read in any letter case: `Phase("oil")` is `Phase.OIL`
- Writers check what Obsidian checks: an incline needs a segment after it,
  rates go up to 10,000,000 a day, inclines down to -100, and effective
  dates run from 2000-01 to 2040-12
- `set_capex` saves each cost to the cent
- `set_monthly_prod` and `set_daily_prod` take numpy and pandas numbers
  directly and store `NaN` as an empty cell
- `expense_models` and `tax_models` list age-based segments in Obsidian's
  order
- A transaction reports the SQLite error that ended it, and a locked
  database inside a write raises `DatabaseLockedError`
- `AGENTS.md` now covers both packages and ships at `upstream_edge/AGENTS.md`
- `*_df` readers are typed `pandas.DataFrame`, with text columns as `object`
  and `None` on every pandas. `MissingDependencyError` is also an
  `ImportError`

## 1.4.0
- Writers round numbers and save price, differential and interest segments
  on the first day of the month, so a value can read back slightly different
  from what you passed in. See "What you read back" in the README
- Writers reject out-of-range values with `ValidationError`, such as a tax
  rate above 0.5 or a forecast b-factor outside 0 to 5
- Fix type-curve forecast segments reading `0.0` instead of `None` in the
  rate and decline fields
- Support Python 3.15

## 1.3.0
- Writes now show in Obsidian's change history.
  `Database.open(path, user="...")` names who; `change_log=False` turns it off
- New `read_only=True` for scripts that only read, and `snapshot()` to save a
  restore point Obsidian lists as a version
- New readers `run_settings()`, `type_curves()` and `model_field_refs()`, and
  `set_run_settings(name, effective_date=...)`
- `forecasts()` also returns the stored monthly volumes of a saved Spatial
  Forecasting run, as rows with `monthly_volumes`; check `row.kind`
- Econ model fields linked to a well attribute stay linked through model,
  well and attribute edits
- Clearer field names: `spud_date`, `completion_date`,
  `first_production_date`, `bottom_hole_latitude`, `bottom_hole_longitude`,
  `expense_model`, `ad_valorem_tax`. The old names still work in code;
  DataFrame columns carry the new ones
- Writers refuse input Obsidian could not read back: rates and costs that are
  not numbers, dates that are not dates, well ids over 16 bytes

## 1.2.1
- Fix `add_well` and other well writers on databases missing newer tables
- New `MissingTableError` for a call that needs a table the database does not
  have yet; it says to open the file once in Obsidian

## 1.2.0
- Add `RsvCat` `PDNP` variant
- Improve default economic model assignment/handling

## 1.1.1
- Clearer docs on model assignment: forecast and price models are scenario-global
  (set with `set_scenario`), while expense, tax, diff, and shrink/yield are
  per-well (set with `set_well_models`). README, `AGENTS.md`, and method
  docstrings now spell out the distinction.

## 1.1.0
- Readers now handle every native data format, including `YYYYMM` production
  months, uppercase forecast phases, type-curve forecast segments, and blank
  optional values
- Interest values (`wi_pct`, `nri_pct`) are percentages from 0 to 100
  (e.g. 75.0 for 75%), matching Obsidian
- Every `delete_*` method now takes `confirm=True`, so destructive calls are
  always explicit
- Clearer validation: enum parameters are checked up front, and data issues
  raise `DataIntegrityError` naming the exact column
- `Database.open()` raises `FileNotFoundError` for missing paths instead of
  creating an empty file

## 1.0.2
- Bundle `AGENTS.md` (the AI-agent orientation guide) inside the wheel at `upstream_edge/obsidian_db/AGENTS.md`, so it ships with `pip install`
- Add an AI-agent pointer to the package docstring naming the bundled guide and its GitHub location
- Promote the `AGENTS.md` callout in the README intro

## 1.0.1
- Version bump for the first PyPI publish; no code changes

## 1.0.0
- Initial version
