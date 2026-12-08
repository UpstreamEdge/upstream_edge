# upstream-edge

[![PyPI version](https://img.shields.io/pypi/v/upstream-edge.svg)](https://pypi.org/project/upstream-edge/)
[![Python versions](https://img.shields.io/pypi/pyversions/upstream-edge.svg)](https://pypi.org/project/upstream-edge/)
[![License](https://img.shields.io/pypi/l/upstream-edge.svg)](https://github.com/UpstreamEdge/upstream_edge/blob/main/LICENSE)
[![CI](https://github.com/UpstreamEdge/upstream_edge/actions/workflows/ci.yml/badge.svg)](https://github.com/UpstreamEdge/upstream_edge/actions/workflows/ci.yml)

A Python library for Obsidian, Upstream Edge's oil and gas reserves software: decline curve and type curve forecasting, price decks and cash flow economics. It reads and writes Obsidian databases (the SQLite `.obsdb` files behind the application) and drives the running Obsidian from scripts and AI agents through its Local API. See [UpstreamEdge.com](https://UpstreamEdge.com) for more information.

If you've wanted to script a custom Obsidian integration with your data sources, batch-update price decks, pull production into a DataFrame, or build economic models automatically, this is the library to make it happen.

It has two parts. `upstream_edge.obsidian_db` reads and writes a database file, and most of this page is about it. `upstream_edge.obsidian_api` drives Obsidian while it runs: economics, auto-forecasts, selections and model changes in the database an engineer has open. See [The running Obsidian](#the-running-obsidian).

- **No build tools or compilers.** `pip install upstream-edge` and you're done.
- **Pandas if you want it.** Every reader has a `_df` sibling that returns a DataFrame. Skip the install and the library never touches pandas.
- **Won't quietly break your database.** Writes that touch more than one table run in a transaction, bad inputs raise clear errors instead of corrupting state, and every delete in `obsidian_db` requires an explicit `confirm=True`.
- **Plays well with AI assistants.** Claude, Cursor, Copilot, and the like can read the library's structured types and docstrings and write working scripts on your behalf.

> **Using an AI assistant?** Point it at [`AGENTS.md`](https://github.com/UpstreamEdge/upstream_edge/blob/main/AGENTS.md) before it writes any code. It's a one-read orientation doc — domain glossary, do's and don'ts, common pitfalls, and an FAQ — built specifically for agents driving this library.

---

## Installation

```bash
pip install upstream-edge                  # core library
pip install upstream-edge[pandas]          # add DataFrame support
```

Requires Python 3.11 or newer.

---

## Quickstart

```python
from upstream_edge.obsidian_db import Database

with Database.open("wells.obsdb") as db:
    for w in db.wells():
        print(w.prop_id, w.lease, w.rsv_cat.value)

    monthly = db.production_monthly("PROP_001")
    print(f"{len(monthly)} months of production")
```

Writes work the same way. Wrap multi-row work in a transaction for speed.

Load production data:

```python
from datetime import date
from upstream_edge.obsidian_db import Database, MonthlyRow

with Database.open("wells.obsdb") as db:
    with db.transaction():
        db.set_monthly_prod([
            MonthlyRow(prop_id="PROP_001", month=date(2026, 1, 1),
                       oil_bbl=2150.0, gas_mscf=3420.0, water_bbl=180.0),
            MonthlyRow(prop_id="PROP_001", month=date(2026, 2, 1),
                       oil_bbl=1980.0, gas_mscf=3180.0, water_bbl=165.0),
            MonthlyRow(prop_id="PROP_001", month=date(2026, 3, 1),
                       oil_bbl=1840.0, gas_mscf=2950.0, water_bbl=152.0),
        ])
```

Or build out a price deck:

```python
from datetime import date
from upstream_edge.obsidian_db import Database, PriceModelSegment

with Database.open("wells.obsdb") as db:
    with db.transaction():
        db.set_price_model("STRIP_2026", [
            PriceModelSegment(date(2026, 1, 1), oil=72.50, gas=3.40, ngl=24.10),
            PriceModelSegment(date(2027, 1, 1), oil=70.00, gas=3.20, ngl=23.00),
        ])
```

---

## Concept tour

If you haven't worked with an Obsidian database before, this is the vocabulary:

- **Databases** are SQLite files, conventionally with the `.obsdb` extension.
- **Wells** are the unit of analysis. Each well has a `PropID` (the library's primary identifier) and optionally an `API10`. Wells carry header info — lease, operator, dates, location, reserve category — plus links to economic models.
- **Production data** comes in two forms: monthly (keyed to the first of the month) and daily.
- **Forecasts** are per-well, per-model, per-phase Arps declines. A `(prop_id, model, phase)` triple can hold multiple segments, each starting on a different date. `model` here is a forecast-model *name*; a scenario applies one such name to all its wells.
- **Economic models** come in five forms — price, expense, tax, differential, shrink/yield — written as shared, named models. They attach to wells in two different ways (see below).
- **Model assignment has two tiers.** **Forecast** and **price** models are *scenario-global*: one of each applies to every well in the scenario, set with `set_scenario`. **Expense, tax, differential, shrink/yield** (plus capex and interest) are *per-well within a scenario*, set with `set_well_models`. The split is deliberate — `set_well_models` has no forecast or price parameter.
- **Interest** (WI / NRI) and **Capex** schedules are per-well, per-model, with their own multi-segment shapes.
- **Scenarios** group these assignments: the scenario-global forecast and price models live on the scenario itself, while the per-well model links live in `well_models`. The `MAIN` scenario always exists.
- **Names ignore letter case and outer spaces.** `main` is `MAIN`, for every model, scenario and run settings name; a file that already holds both spellings keeps both, each reached by its exact spelling.
- **Well attributes** is a user-defined table — extra columns you add at runtime (text, numeric, or date).

---

## API reference

Everything lives on the `Database` class.

### Opening, closing, transactions

```python
Database.open(path: str | Path, *, read_only: bool = False,
              change_log: bool = True, user: str | None = None) -> Database
db.close() -> None
with Database.open(path) as db: ...
db.path -> Path
db.read_only -> bool
db.transaction() -> ContextManager[None]
db.snapshot() -> Path
```

Opening gives you read/write access. The path must be an existing database — `Database.open` raises `FileNotFoundError` rather than creating an empty file. Reads share the file with Obsidian normally. A write raises `DatabaseLockedError`, and writes nothing, if another program has the file busy at that moment (Obsidian reading or saving it, another script); wait and retry. Writers called outside a transaction get one implicitly; wrap multi-row work explicitly.

- **`read_only=True`** opens the file for reading only. Every writer raises `ReadOnlyDatabaseError`, and the connection itself cannot change or write-lock the file. Use it for any script that only reads, above all while Obsidian has the file open.
- **`change_log`** and **`user`** control what a write records about itself; see [What a write records](#what-a-write-records).
- **`snapshot()`** saves a restore point, worth taking once before a bulk change that is hard to undo. Each call saves a full copy, so it is not something to call before every write. It writes a copy of the file as it is now into the `_Archive` folder beside it, named for the file and the minute (`Field_20261124_1530.obsdb`), which is where Obsidian's own *Archive Current DB* button puts one, so Database mode lists it as a version to open or branch from. The database then records the copy as the version it descends from, as Obsidian does. It returns the copy's path. It needs SQLite 3.27 or later, which every current Python has. It cannot run inside a transaction or on a read-only database, and if the copy cannot be recorded (another process holds the write lock) no copy is left behind.
- **Versions do not have to match.** The library does not check which Obsidian saved a file, and it names every column it writes. A column a newer Obsidian added is left alone on every row the library does not replace, and `copy_well` carries it along. A whole-replace writer (`set_forecast`, `set_price_model` and the like) writes fresh rows, so such a column is empty on the rows it replaced.

### Readers

Most readers are collection readers: they take optional filters (positional or keyword), and omitting them — or passing `None` — returns every row. The single-item lookups instead take a required identifier: `well` and `well_by_api` return one well or `None`, and `well_attributes` returns one well's attributes or raises `WellNotFoundError`.

**Wells**

```python
db.wells() -> list[Well]
db.well(prop_id: str) -> Well | None
db.well_by_api(api_10: str) -> Well | None
```

**Production**

```python
db.production_monthly(prop_id: str | None = None) -> list[MonthlyRow]
db.production_daily(prop_id: str | None = None) -> list[DailyRow]
```

**Forecasts**

```python
db.forecasts(prop_id: str | None = None, model: str | None = None) -> list[Forecast]
db.type_curves(name: str | None = None) -> list[TypeCurve]
```

`forecasts()` returns a forecast as one list. A phase's forecast is its rows in order of `start`, and `row.kind` says what each row is:

- `ForecastKind.DECLINE`: an Arps decline segment (`rate_init`, `decline_init`, `b_factor`, `decline_min`).
- `ForecastKind.TYPE_CURVE`: a segment that follows the saved type curve named in `type_curve`. The type curve defines the shape, so the rate fields are `None`.
- `ForecastKind.MONTHLY_VOLUMES`: stored monthly volumes. `monthly_volumes` holds one volume per month from `start` (bbl for oil and water, Mcf for gas), and the rate fields are `None`. A saved Spatial Forecasting run writes these ahead of the segments. Obsidian uses them as they are for the months they cover, and the segments carry the forecast on after the last one.

```python
for row in db.forecasts("PROP_001", model="MAIN"):
    if row.kind is ForecastKind.MONTHLY_VOLUMES:
        print(row.phase.value, "stored months from", row.start, sum(row.monthly_volumes))
    else:
        print(row.phase.value, "segment from", row.start, row.rate_init)
```

The library does not write stored monthly volumes, and a `MONTHLY_VOLUMES` row is not a segment: `set_forecast` refuses a decline segment with no numbers. `set_forecast` on a phase that starts with stored months writes its segments and leaves the stored months as they are. A segment that starts after them is the ordinary case. One that starts earlier warns with `MonthlyVolumesWarning`, because Obsidian starts the phase at the first stored month and a segment has no effect until they end.

`type_curves()` returns the saved type curves, one row per curve and phase; a forecast segment that follows one names it in `type_curve`. A `TypeCurve` builds up from `rate_start` to `rate_init` over `build_up_months`, declines at `decline_bridge` for `bridge_months`, then follows the Arps decline (`decline_init`, `b_factor`, `decline_min`, named as a forecast segment names them). Rates are per day at `normalization_lateral_length_ft`, which is `None` for a curve that is not normalized. `analog_apis` are the wells it was fitted to, and `fit_pxx`, `fit_kind` and `fit_forecasts_from` say how (all `None` where the file does not record it). The library does not write type curves; the running Obsidian does (`app.type_curves.run`, in "The running Obsidian").

**Economic models**

```python
db.price_models(name: str | None = None) -> list[PriceModel]
db.expense_models(name: str | None = None) -> list[ExpenseModel]
db.tax_models(name: str | None = None) -> list[TaxModel]
db.diff_models(name: str | None = None) -> list[DiffModel]
db.shrink_yield_models(name: str | None = None) -> list[ShrinkYieldModel]
db.model_field_refs(kind: ModelKind | None = None,
                    name: str | None = None) -> list[ModelFieldRef]
```

A field of an expense, tax, differential or shrink/yield model can be **read per well**: every well is charged its own value, taken from one of its well attribute columns, and the number stored on the model is only a fallback. Obsidian's model editor sets this up, and an ARIES import does. `model_field_refs()` lists those fields: the model's `kind` and `name`, the `segment` (its place in what the model's reader returns, so `db.expense_models(ref.name)[ref.segment]`), the `field`, and the attribute `column`. Check it before reading a model's numbers as what every well is charged. A tax rate's column holds percentages (4.5 is 4.5%), where the model's own number is a fraction.

**Per-well economic linkage**

```python
db.well_models(prop_id: str | None = None, scenario: str | None = None) -> list[WellModels]
db.interest(prop_id: str | None = None, model: str | None = None) -> list[Interest]
db.capex(prop_id: str | None = None, model: str | None = None) -> list[Capex]
db.abandonment(prop_id: str | None = None, model: str | None = None) -> list[Abandonment]
```

**Scenarios**

```python
db.scenarios(name: str | None = None) -> list[Scenario]
```

A `Scenario` row carries the scenario-level models — `forecast_model` and `price_model`. Per-well model links (expense, tax, diff, etc.) live in `well_models`, not here.

**Run settings**

```python
db.run_settings(name: str | None = None) -> list[RunSettings]
```

A run settings holds what an economics run is made with; Obsidian's ribbon picks one by name. `RunSettings` carries `effective_date` (the first day of the month economics run from), `cutoff_method` with `cutoff_delay_months`, `abandonment_delay_months`, and the after-tax choices (`after_tax`, `federal_tax_rate_pct`, `tangible_recovery_years`, `idc_method`; the last three are `None` unless `after_tax` is on). Each value is read the way Obsidian reads it, so the answer is what Obsidian runs with. That includes its three presets, `STANDARD`, `LOSSOK` and `STANDARD-AFIT`, whose cutoff and abandonment timing (and, for `STANDARD-AFIT`, tax choices) Obsidian holds to the preset whatever the file says.

**Reservoir and Subsurface**

```python
db.surveys(prop_id: str | None = None) -> list[SurveyPoint]
db.reservoirs(prop_id: str | None = None) -> list[Reservoir]
db.completions(prop_id: str | None = None) -> list[Completion]
db.perfs(prop_id: str | None = None) -> list[Perfs]
```

**Well attributes**

```python
db.list_attribute_columns() -> list[AttributeColumn]
db.well_attributes(prop_id: str) -> dict[str, str | float | date]
db.all_well_attributes() -> dict[str, dict[str, str | float | date]]
```

### DataFrame adapter

Every reader that returns a list or dict has a `_df` sibling that returns a pandas DataFrame (the single-well lookups `well` / `well_by_api` are the exception):

```python
db.wells_df() -> pandas.DataFrame
db.production_monthly_df(prop_id=None) -> pandas.DataFrame
# ... and so on for every reader.
```

A few conventions across the board:

- Columns match the row dataclass fields in declaration order.
- The index is always a default `RangeIndex` — time-series readers leave `month` / `date` as regular columns.
- Optional fields become nullable (`NaN`, `NaT`, `None`).
- Enums show up as their `.value` string.
- Empty results return an empty DataFrame with the right columns — never `None`.

Pandas is imported lazily inside the method; if it isn't installed, you'll get `MissingDependencyError`.

### Writers

**Wells**

```python
db.add_well(prop_id: str, *, rsv_cat: RsvCat, api_10: str | None = None,
            **header_fields) -> None
db.set_well_header(prop_id: str, **fields) -> None
db.copy_well(from_prop_id: str, to_prop_id: str) -> None
db.delete_well(prop_id: str, *, confirm: bool) -> None
```

`add_well` creates the well so it is immediately usable: every model assignment starts on `MAIN`, the same default a well created inside Obsidian gets. Follow with `set_interest`, `set_abandonment`, `set_well_models`, or `set_well_attribute` to customize as needed.

`delete_well` and `copy_well` cover the well's Main row, its rows in Monthly, Daily, Forecast, WellModels, Interest, Capex, Abandonment, Survey, Reservoir, Completion, Perfs and WellAttributes, a couple of rarely used per-well tables, and its individual econ models. Tables newer Obsidian versions key by PropID are left alone.

**Production**

```python
db.set_monthly_prod(rows: list[MonthlyRow]) -> None
db.set_daily_prod(rows: list[DailyRow]) -> None
db.delete_monthly_prod(prop_id: str | None = None, *, confirm: bool = False) -> None
db.delete_daily_prod(prop_id: str | None = None, *, confirm: bool = False) -> None
```

Production writers take a flat list of rows — single-well or multi-well, the library groups by `prop_id` internally. `set_monthly_prod` upserts by `(prop_id, month)`; `set_daily_prod` upserts by `(prop_id, date)`. `set_monthly_prod` also fills a well's spud, completion and first production dates with its earliest production month where they are empty. A volume or rate is any real number or `None`: a numpy or pandas number (an integer column too) is stored as the same number, and `NaN` is stored as an empty cell, as `None` is. Text, a boolean and `pandas.NA` are refused, naming the well, the month or day and the field, and a call that refuses one row writes none.

**Forecasts**

```python
db.set_forecast(prop_id: str, model: str, phase: Phase,
                segments: list[ForecastSegment]) -> None
db.delete_forecast(prop_id: str | None = None, model: str | None = None,
                   phase: Phase | None = None, *, confirm: bool = False) -> None
```

`delete_forecast` deletes a forecast whole: its segments and any stored monthly volumes it starts with. With a `phase` it deletes that phase's segments and clears that phase's stored months, keeping the other phases', as deleting one phase in Obsidian does. Called with no well, it deletes for every well.

**Reservoir and Subsurface**

```python
db.set_surveys(prop_id: str, points: list[SurveyPointInput]) -> None
db.set_reservoir(prop_id: str, reservoir: str, *,
                 top_depth_ft: float,
                 thickness_ft: float | None = None) -> None
db.set_completion(prop_id: str, *,
                  frac_proppant_lb: float | None = None,
                  frac_fluid_bbl: float | None = None,
                  frac_stages: int | None = None) -> None
db.set_perfs(prop_id: str, perfs: list[PerfsInput]) -> None

db.delete_surveys(prop_id: str | None = None, *, confirm: bool = False) -> None
db.delete_reservoir_data(prop_id: str | None = None, *,
                         reservoir: str | None = None,
                         confirm: bool = False) -> None
db.delete_completion(prop_id: str, *, confirm: bool = False) -> None
db.delete_perfs(prop_id: str | None = None, *, confirm: bool = False) -> None
```

Whole-list writers (`set_surveys`, `set_perfs`) replace every row for the prop_id; field-level setters leave the other fields alone.

**Economic models**

```python
db.set_price_model(name: str, segments: list[PriceModelSegment]) -> None

# Named, shared models — any well can reference the same name.
db.set_expense_model(name: str, segments: list[ExpenseModelSegment]) -> None
db.set_tax_model(name: str, segments: list[TaxModelSegment]) -> None
db.set_diff_model(name: str, segments: list[DiffModelSegment]) -> None
db.set_shrink_yield_model(name: str, *,
                          gas_shrink_frac: float,
                          ngl_yield_bbl_mmscf: float) -> None

db.delete_price_model(name: str, *, confirm: bool = False) -> None
db.delete_expense_model(name: str, *, confirm: bool = False) -> None
# Same shape for tax / diff / shrink_yield.
```

`set_*_model` writes a shared, named model; wells reference it by name through `set_well_models`.

Where a model has fields that are read per well (`model_field_refs()`), the writers keep those references true, by Obsidian's own rules. Writing the model warns with `ModelFieldRefWarning`, because the numbers written for those fields are only the fallback. A write that keeps the number of segments moves each reference with its segment, in order of start; a write that changes the number of segments is refused with `ValidationError`, since a reference then has no segment to belong to. Deleting a model deletes its references. A well's individual models keep theirs through `copy_well`, `delete_well`, and a scenario copy or delete.

**Interest, capex, abandonment**

```python
db.set_interest(prop_ids: str | list[str], model: str,
                segments: list[InterestSegment]) -> None
db.set_capex(prop_id: str, model: str, items: list[CapexItem]) -> None
db.set_abandonment(prop_id: str, model: str, cost_gross: float) -> None

db.delete_interest(prop_ids: str | list[str] | None = None,
                   model: str | None = None, *, confirm: bool = False) -> None
db.delete_capex(prop_id: str | None = None, model: str | None = None,
                *, confirm: bool = False) -> None
```

`set_interest` writes the same schedule to every well in `prop_ids` (single string or list). The first time a model name is used, every other well gets a 0% row on it, so that no well is without one. Interest values are percentages from 0 to 100, e.g. 75.0 for 75%. Segments are saved on the first day of their month, and only one segment is allowed per month.

Every well keeps an abandonment cost for each model, so there is no `delete_abandonment` — call `set_abandonment(prop_id, model, 0.0)` to clear it.

**Scenarios and well-to-model assignment**

```python
db.create_scenario(name: str, *, copy_from: str | None = None) -> None
db.delete_scenario(name: str, *, confirm: bool) -> None
db.set_scenario(name: str, *,
                forecast_model: str | None = None,
                price_model: str | None = None) -> None

db.set_well_models(prop_ids: str | list[str], scenario: str, *,
                   expense_model: str | None = None,
                   capex_model: str | None = None,
                   diff_model: str | None = None,
                   tax_model: str | None = None,
                   shrink_yield_model: str | None = None,
                   interest_model: str | None = None) -> None
```

`set_well_models` is a partial update — only kwargs you pass get written. Named-entity references (`expense_model`, `diff_model`, `tax_model`, `shrink_yield_model`) are checked before anything is written (`ModelNotFoundError`). Label tags (`capex_model`, `interest_model`) emit a `UserWarning` if no matching rows exist yet — a friendly typo guard.

**Run settings**

```python
db.set_run_settings(name: str, *, effective_date: date | None = None) -> None
```

Sets a run settings' effective date: the first day of a month from 2000-01 to 2040-12 (the years Obsidian's Economics ribbon offers), for example `date(2026, 7, 1)`. Each run settings keeps its own. A name the database does not have raises `ModelNotFoundError`. The other choices of a run settings are read-only here.

**Well attributes**

```python
db.set_well_attribute(prop_id: str, column: str,
                      value: str | float | date) -> None
db.set_well_attributes_bulk(updates: list[WellAttributeUpdate]) -> None

db.add_well_attribute_column(name: str, attr_type: AttributeType,
                             default: str | float | date | None = None) -> None
db.rename_well_attribute_column(old: str, new: str) -> None
db.delete_well_attribute_column(name: str, *, confirm: bool,
                                detach_model_refs: bool = False) -> None
```

An econ model field that reads a column per well (`model_field_refs()`) follows the column through a rename. Deleting such a column is refused with `ValidationError` unless you pass `detach_model_refs=True`, which removes the references with it; those fields then use the number stored on the model.

Adding a column backfills the default for every existing well, and the default
is stored on the column itself, so wells added later with `add_well` start with
it too. Obsidian gives a well it adds the type default instead: 0, 2000-01-01,
or empty text.

### Row dataclasses

All row types are immutable.

**Read types:** `Well`, `MonthlyRow`, `DailyRow`, `Forecast`, `TypeCurve`, `PriceModel`, `ExpenseModel`, `TaxModel`, `DiffModel`, `ShrinkYieldModel`, `ModelFieldRef`, `WellModels`, `Interest`, `Capex`, `Abandonment`, `Scenario`, `RunSettings`, `SurveyPoint`, `Reservoir`, `Completion`, `Perfs`, `AttributeColumn`.

**Write-input types** (body-only — the natural-key columns come from the writer's positional args): `ForecastSegment`, `PriceModelSegment`, `ExpenseModelSegment`, `TaxModelSegment`, `DiffModelSegment`, `InterestSegment`, `CapexItem`, `WellAttributeUpdate`, `SurveyPointInput`, `PerfsInput`.

`MonthlyRow` and `DailyRow` work for both reads and writes. The production writers take a flat list with each row carrying its own `prop_id`, so the same call works for one well or for thousands.

### Enums

```python
RsvCat       = PDP | PDNP | SHUT_IN | DUC | PUD | PROB | POSS |
               LOC | TA | PA | SWD | UNSPECIFIED | DATA
Phase        = OIL | GAS | WATER
CapexJobType = DRILLING | COMPLETIONS | FACILITIES | SURFACE_WORK |
               PUMP_REPAIR | TUBING_REPAIR | ROD_REPAIR |
               CASING_REPAIR | OTHER
DiffType      = DOLLAR | FRACTION
AttributeType = TEXT | NUMERIC | DATE
ForecastKind  = DECLINE | TYPE_CURVE | MONTHLY_VOLUMES
ModelKind     = PRICE | EXPENSE | TAX | DIFF | SHRINK_YIELD
CutoffMethod  = ECON_LIMIT | ECON_LIMIT_DELAY | LAST_POSITIVE | LOSS_OK
IdcMethod     = EXPENSE_IMMEDIATELY | AMORTIZE_60_MONTHS
TypeCurveFitKind = AUTO | CUSTOM
```

Expense and tax model segments carry a `kind` plus the field that kind needs:

```python
ExpenseModelKind = SIMPLE | AGE_BASED | DATE_BASED
TaxModelKind     = SIMPLE | AGE_BASED | DATE_BASED

ExpenseModelSegment(kind=ExpenseModelKind.SIMPLE, fixed_monthly=2500.0, ...)
ExpenseModelSegment(kind=ExpenseModelKind.AGE_BASED, age_months=18,
                    fixed_monthly=2500.0, ...)
ExpenseModelSegment(kind=ExpenseModelKind.DATE_BASED,
                    start_date=date(2026, 1, 1),
                    fixed_monthly=2500.0, ...)
```

`SIMPLE` rejects both `age_months` and `start_date`; `AGE_BASED` requires `age_months`; `DATE_BASED` requires `start_date`. Same shape on `TaxModelSegment`.

### What you read back

A value can read back slightly different from what you passed in:

- **Numbers are rounded** to between two and five decimals, depending on the field, and kept to about seven significant digits.
- **Price, differential and interest segments are monthly.** Each is saved on the first day of its month, and only one segment is allowed per month. Forecast segments, capex lines and dated expense or tax segments keep their exact day.
- **Expense and tax models cover a well's whole life.** A model with a single segment is saved as `SIMPLE`, whatever start you gave it. The one exception is an age-based expense model that starts after month 0: it gets an extra month-0 copy of its first segment. In a model with several segments, a `SIMPLE` segment reads back as `DATE_BASED`, dated 2000-01-01.

Out-of-range values raise `ValidationError`, for example a tax rate above 0.5, a forecast b-factor outside 0 to 5, a decline of 1 or more, a negative rate or one above 10,000,000 a day, or an incline whose decline is below -100 (-10,000%). The message names the limit. A forecast incline (equal negative declines with a b-factor of 0) ramps up to the next segment's `rate_init`, so `set_forecast` refuses one that is the last segment of its phase; add a decline segment after it.

### Exceptions

All inherit from `ObsidianDbError`.

| Exception | When |
|---|---|
| `DatabaseLockedError` | Another process holds the SQLite write lock during a write transaction. |
| `ReadOnlyDatabaseError` | A write on a database opened with `read_only=True`. |
| `DataIntegrityError` | The database contains data the library can't interpret (e.g. missing column). |
| `MissingTableError` | A `DataIntegrityError`: the database has no table the call needs, usually because it predates that table (see [Older databases](#older-databases)). Carries `.table`. |
| `WellNotFoundError` | A PropID you referenced doesn't exist. Carries `.prop_id`. |
| `ModelNotFoundError` | A named model you referenced doesn't exist. Carries `.model_kind` and `.name`. |
| `DuplicateError` | An `add_*` was called for a key that already exists. |
| `ValidationError` | Invalid input — bad value, unknown column, mutually-exclusive kwargs. |
| `MissingDependencyError` | Pandas isn't installed and you called a `_df` method. |

Error messages name the method, the offending input, and the valid alternatives where the API can determine them.

Two warnings (each a `UserWarning`) flag a write that will not do what it looks like: `MonthlyVolumesWarning`, when a segment is written to start inside or before a forecast's stored monthly volumes, and `ModelFieldRefWarning`, when a model is written while one of its fields is read per well.

### Values and conventions

- **Dates** use `datetime.date`. Monthly fields are keyed to the first of the month.
- **Percentages** use two conventions: severance/ad-valorem tax rates are fractions in `[0, 0.5]` (`0.046` for 4.6%) and `gas_shrink_frac` is a fraction in `[0, 1]`; interest `wi_pct` / `nri_pct` and a run settings' `federal_tax_rate_pct` run `0`–`100` (`75.0` for 75%). Out-of-range values raise `ValidationError`.
- **Volumes**: oil in barrels (`bbl`), gas in MSCF, water in barrels. Daily rates use `bopd` / `mcfd` / `bwpd`.
- **Identifiers**: `PropID` is a plain string; `API10` is exactly ten digits.
- **Enums** round-trip as their `.value` string.
- **Empty inputs** to whole-replace writers raise `ValidationError` and point at the corresponding `delete_*` method. Empty inputs to per-key upserts are a silent no-op.
- **`set_*` is idempotent.** Safe to retry after a hiccup.
- **Every delete** requires `confirm=True`. The library would rather make you type one extra word than vaporize a quarter's work by accident.

### What a write records

Obsidian keeps a `ChangeLog` table that records *that* something changed: which table, which well, which model, when, and by whom. It never holds old or new values. It is what fills **Forecast Last Changed** and **Changed By** in Obsidian's well table. The library writes the same rows Obsidian writes for its own edits, by the same rules:

- **One row per changed object.** Saving all three phases of a well's forecast model is one row (`Forecast`, the well, the model name). A header edit is one row per field whose value changed (`Main`, the well, the column name). Interests and capital log the well and the model; assignments log the well and the scenario. A named price, expense, tax, differential or shrink/yield model logs its name and no well, and so does a run settings whose effective date moved.
- **Production, surveys, completions, perfs, attributes and scenarios are not logged.** Obsidian does not log them either.
- **The rows say the change came from outside Obsidian** (`source` 3), and carry the `user` you passed to `Database.open`. Obsidian writes the sign-in email there; left out, the rows name no one.
- **They commit with the change.** A transaction that rolls back leaves no row.
- **A repeat is folded.** A second change to the same object on the same connection within 30 seconds adds no second row.
- **Deleting a well deletes its rows.**

Every write also sets the file's last-modified time, which Obsidian shows in Database mode.

Obsidian reads the log when it loads a database. If you write while Obsidian has the file open, it picks up the data itself within a second or two, and the Last Changed columns follow the next time the file is loaded.

Pass `change_log=False` to `Database.open` when you load a new database in bulk and a row per well would only be noise. Nothing else changes: the data is written the same way.

A file last opened by an Obsidian from before the log existed has no `ChangeLog` table. It is written exactly as before, without log rows.

### Older databases

Obsidian adds every table its current version uses each time it opens a
database. A file last saved by an older Obsidian, or a new blank database
written from Python before Obsidian has loaded it, can be missing some of them.

- A missing `WellAttributes` table is handled for you: `add_well` and
  `add_well_attribute_column` create it, with a row for every existing well.
  Until then the attribute readers return no attributes, and the other
  attribute writers raise `ValidationError` for an unknown column, since a file
  with no table has no attribute columns.
- `delete_well` and `copy_well` skip any of their tables the file does not
  have, `WellModels` included.
- A file without `ForecastVolumes` has no stored monthly volumes; `forecasts()`
  returns its segments.
- A file without `ChangeLog` is written without log rows.
- A file without `EconModelFieldRefs` has no per-well model fields:
  `model_field_refs()` returns an empty list, and the writers never create
  the table.
- Run settings from before the after-tax columns read with `after_tax` off,
  and type curves from before the fit columns read with the `fit_*` fields
  and `saved_by` / `saved_at` as `None`.
- Any other read or write that needs a missing table raises `MissingTableError`
  and writes nothing. Open the file once in Obsidian, then retry.

To build a database from scratch, create it with Obsidian's **Blank Database**
button. Current Obsidian versions write every current table into the new file.

### Logging

The library logs to `logging.getLogger("upstream_edge.obsidian_db")` with a `NullHandler` attached at import. Configure handlers in your application; the library never calls `print`.

### Thread safety

`Database` instances are not thread-safe. Open one per thread.

---

## Cookbook

Worked recipes for the common things people do. The first few show the imports and the `with Database.open(...) as db:` line; the shorter ones after them leave those out.

### List every well in a database

```python
from upstream_edge.obsidian_db import Database

with Database.open("wells.obsdb") as db:
    for w in db.wells():
        print(w.prop_id, w.lease, w.rsv_cat.value)
```

### Multiple writes in one transaction

```python
from upstream_edge.obsidian_db import Database, RsvCat

with Database.open("wells.obsdb") as db:
    with db.transaction():
        db.add_well("PROP_999", rsv_cat=RsvCat.PUD, lease="NEW LEASE 1H")
        db.set_well_header("PROP_999", operator="Mitchell", state="TX", county="Midland")
```

### Take a restore point, then move the effective date

```python
from datetime import date
from upstream_edge.obsidian_db import Database

with Database.open("wells.obsdb", user="dana@example.com") as db:
    restore_point = db.snapshot()          # wells_20261124_1530.obsdb in _Archive
    db.set_run_settings("STANDARD", effective_date=date(2026, 7, 1))
    print("to undo, open", restore_point.name, "in Obsidian's Database mode")
```

### Find the model fields that are read per well

```python
from upstream_edge.obsidian_db import Database

with Database.open("wells.obsdb", read_only=True) as db:
    for ref in db.model_field_refs():
        print(f"{ref.kind.value} model {ref.name}: {ref.field} comes from "
              f"each well's {ref.column!r} attribute")
```

### Filter wells and pull first-prod dates

```python
from upstream_edge.obsidian_db import Database, RsvCat

with Database.open("wells.obsdb") as db:
    targets = [w for w in db.wells()
               if w.rsv_cat == RsvCat.PUD and w.operator == "Mitchell"]
    for w in targets:
        print(w.prop_id, w.first_production_date)
```

### Export monthly production to a DataFrame

```python
with Database.open("wells.obsdb") as db:
    df = db.production_monthly_df("PROP_001")
    df.to_csv("prop_001_monthly.csv", index=False)
```

### Cumulative oil through an as-of date

```python
from datetime import date

with Database.open("wells.obsdb") as db:
    cutoff = date(2026, 1, 1)
    for prop_id in ("PROP_001", "PROP_002"):
        rows = db.production_monthly(prop_id)
        cum = sum(r.oil_bbl or 0.0 for r in rows if r.month < cutoff)
        print(prop_id, f"{cum:,.0f} bbl")
```

### Three-segment price model

```python
from datetime import date
from upstream_edge.obsidian_db import Database, PriceModelSegment

with Database.open("wells.obsdb") as db:
    db.set_price_model("STRIP_2026", [
        PriceModelSegment(date(2026, 1, 1), oil=72.50, gas=3.40, ngl=24.10),
        PriceModelSegment(date(2027, 1, 1), oil=70.00, gas=3.20, ngl=23.00),
        PriceModelSegment(date(2028, 1, 1), oil=68.00, gas=3.10, ngl=22.00),
    ])
```

### Apply a forecast and price deck to a scenario

Forecast and price models are scenario-global: build them under a name, then point the scenario at that name. (Use `set_scenario`, not `set_well_models` — the latter handles only the per-well model kinds.)

```python
from datetime import date
from upstream_edge.obsidian_db import (
    Database, ForecastSegment, Phase, PriceModelSegment,
)

with Database.open("wells.obsdb") as db:
    with db.transaction():
        # 1. Store the curve under a forecast-model name and the deck under its name.
        db.set_forecast("PROP_001", model="BASE", phase=Phase.OIL, segments=[
            ForecastSegment(start=date(2026, 6, 1), rate_init=450.0,
                            decline_init=0.65, b_factor=1.1, decline_min=0.06),
        ])
        db.set_price_model("STRIP_2026", [
            PriceModelSegment(date(2026, 1, 1), oil=72.50, gas=3.40, ngl=24.10),
        ])
        # 2. Apply both to the scenario — globally, for every well in it.
        db.set_scenario("MAIN", forecast_model="BASE", price_model="STRIP_2026")
```

To read back what a scenario actually uses, resolve the name through the scenario:

```python
with Database.open("wells.obsdb") as db:
    sc = db.scenarios("MAIN")[0]
    curves = db.forecasts("PROP_001", model=sc.forecast_model)
    deck = db.price_models(sc.price_model)
```

### Simple expense model assigned to a scenario

```python
from upstream_edge.obsidian_db import (
    Database, ExpenseModelSegment, ExpenseModelKind,
)

with Database.open("wells.obsdb") as db:
    with db.transaction():
        db.set_expense_model(
            "STD_OPEX",
            segments=[ExpenseModelSegment(
                kind=ExpenseModelKind.SIMPLE,
                fixed_monthly=2500.0,
                variable_oil=4.50, variable_gas=0.30, variable_water=1.10,
            )],
        )
        db.set_well_models(
            ["PROP_001", "PROP_002"], scenario="MAIN",
            expense_model="STD_OPEX",
        )
```

### Age-based tax model

```python
from upstream_edge.obsidian_db import (
    Database, TaxModelSegment, TaxModelKind,
)

with Database.open("wells.obsdb") as db:
    db.set_tax_model(
        "TX_PERMIAN",
        segments=[
            TaxModelSegment(
                kind=TaxModelKind.AGE_BASED, age_months=18,
                sev_tax_oil=0.046, sev_tax_gas=0.075,
                sev_tax_ngl=0.046, ad_valorem_tax=0.025,
            ),
            TaxModelSegment(
                kind=TaxModelKind.SIMPLE,
                sev_tax_oil=0.046, sev_tax_gas=0.075,
                sev_tax_ngl=0.046, ad_valorem_tax=0.025,
            ),
        ],
    )
```

### Date-based diff model

```python
from datetime import date
from upstream_edge.obsidian_db import (
    Database, DiffModelSegment, DiffType,
)

with Database.open("wells.obsdb") as db:
    db.set_diff_model(
        "MIDLAND_DIFF",
        segments=[DiffModelSegment(
            start_date=date(2026, 1, 1),
            oil_method=DiffType.DOLLAR, oil_diff=-2.50,
            gas_method=DiffType.FRACTION, gas_diff=0.92,
            ngl_method=DiffType.FRACTION, ngl_diff=0.35,
        )],
    )
```

### Single-segment Arps decline forecast

```python
from datetime import date
from upstream_edge.obsidian_db import Database, ForecastSegment, Phase

with Database.open("wells.obsdb") as db:
    db.set_forecast("PROP_001", model="BASE", phase=Phase.OIL,
                    segments=[ForecastSegment(
                        start=date(2026, 6, 1),
                        rate_init=450.0,
                        decline_init=0.65,
                        b_factor=1.1,
                        decline_min=0.06,
                    )])
```

### Multi-segment forecast (flush, decline, terminal)

```python
with Database.open("wells.obsdb") as db:
    db.set_forecast("PROP_001", model="BASE", phase=Phase.OIL, segments=[
        ForecastSegment(start=date(2026, 6, 1),  rate_init=620.0, decline_init=0.95, b_factor=1.4, decline_min=0.06),
        ForecastSegment(start=date(2026, 12, 1), rate_init=410.0, decline_init=0.65, b_factor=1.1, decline_min=0.06),
        ForecastSegment(start=date(2030, 1, 1),  rate_init=120.0, decline_init=0.06, b_factor=0.0, decline_min=0.06),
    ])
```

### Bulk-import monthly production for many wells

```python
import csv
from datetime import date
from upstream_edge.obsidian_db import Database, MonthlyRow

with Database.open("wells.obsdb") as db, db.transaction():
    with open("production.csv") as f:
        rows = [MonthlyRow(
            prop_id=r["prop_id"],
            month=date.fromisoformat(r["month"]),
            oil_bbl=float(r["oil_bbl"]),
            gas_mscf=float(r["gas_mscf"]),
            water_bbl=float(r["water_bbl"]),
        ) for r in csv.DictReader(f)]
    db.set_monthly_prod(rows)
```

### Replace a well's directional survey

```python
from upstream_edge.obsidian_db import SurveyPointInput

points = [SurveyPointInput(
    point_md=md, point_tvd=tvd,
    azimuth_angle=az, inclination_angle=incl,
    deviation_ns=ns, deviation_ew=ew,
) for md, tvd, az, incl, ns, ew in load_survey_csv("survey.csv")]  # your own loader

with Database.open("wells.obsdb") as db:
    db.set_surveys("PROP_001", points)
```

### Add a custom date attribute and backfill from CSV

```python
import csv
from datetime import date
from upstream_edge.obsidian_db import (
    Database, AttributeType, WellAttributeUpdate,
)

with Database.open("wells.obsdb") as db, db.transaction():
    db.add_well_attribute_column("LeaseExpiry", AttributeType.DATE)
    updates = []
    with open("lease_expiry.csv") as f:
        for r in csv.DictReader(f):
            updates.append(WellAttributeUpdate(
                prop_id=r["prop_id"],
                column="LeaseExpiry",
                value=date.fromisoformat(r["expiry"]),
            ))
    db.set_well_attributes_bulk(updates)
```

### Copy a scenario and swap its diff model

```python
with Database.open("wells.obsdb") as db, db.transaction():
    db.create_scenario("MIDLAND_DIFF_TEST", copy_from="MAIN")
    prop_ids = [wm.prop_id for wm in db.well_models(scenario="MIDLAND_DIFF_TEST")]
    db.set_well_models(prop_ids, scenario="MIDLAND_DIFF_TEST",
                       diff_model="MIDLAND_DIFF")
```

### Bulk-update multi-segment interest for 200 wells

```python
from datetime import date
from upstream_edge.obsidian_db import Database, InterestSegment

prop_ids = [f"PROP_{i:03d}" for i in range(1, 201)]
segments = [
    InterestSegment(start=date(2026, 1, 1), wi_pct=100.0, nri_pct=75.0),
    InterestSegment(start=date(2031, 1, 1), wi_pct=100.0, nri_pct=80.0),
]
with Database.open("wells.obsdb") as db, db.transaction():
    db.set_interest(prop_ids, model="MAIN", segments=segments)
```

---

## The running Obsidian

`upstream_edge.obsidian_db` reads and writes a database file. `upstream_edge.obsidian_api` talks to Obsidian itself while it runs on your computer. A call does what the matching screen does, through the same code: economics come from Obsidian's own engine, and a change shows on screen and in the change history at once.

Turn it on in Obsidian's Settings window: **Local API for scripts and AI agents**. It listens on this computer only, and there is nothing more to install. This library never sends a call through a proxy. A program that calls the Local API with its own HTTP code instead (curl, `requests`, `httpx`, `urllib`) must set `NO_PROXY=127.0.0.1` and write `127.0.0.1`, not `localhost`: where `HTTP_PROXY` or `ALL_PROXY` is set, those tools send the request to the proxy and it fails.

```python
from upstream_edge.obsidian_api import App

with App.connect(caller="quick_start.py") as app:
    print(app)  # which Obsidian, and the database it has open

    wells = app.wells.list(columns=["operator", "reservoir", "forecast_eur_oil_bbl"])
    print(len(wells), "wells:", wells.fields)

    oneline = app.economics.run(wells={"set": "all"})
    for row in oneline.records()[:5]:
        print(row["prop_id"], row["npv10_usd"], row["eur_oil_bbl"])
```

What it can do:

| | Calls on `app` |
|---|---|
| Wells | `wells.list`, `wells.production`, `wells.interests`, `wells.select`, `wells.show_only`, `wells.clear`, `wells.add_filter`, `wells.remove_filter`, `wells.clear_filters`, `wells.delete`, `selection` |
| Forecasts | `forecast.get`, `forecast.set`, `forecast.run` (auto-forecast, with its fit window `fit_window`, a look-back date `cutoff`, b-factor bounds `b_factor_min` and `b_factor_max`, terminal decline `decline_min`, the production it reads `data`, analog cohort guidance `cohort_guidance` and trailing zeros `ignore_trailing_zeros`), `forecast.copy`, `forecast.volumes`, `forecast.show` (the model on the Forecast screen, with others drawn behind it) |
| Type curves | `type_curves.run` (fit a curve from analog wells at a percentile; a preview unless `save=True`), `type_curves.apply` (a saved curve as wells' forecast on a model), `type_curves.get` |
| Schedules | `schedule.shift`, `schedule.set`, `schedule.get` (an undeveloped well's spud, completion and first production dates, with every forecast and capex line dated from them) |
| Economics | `economics.run` (the Oneline), `economics.run_cashflow`, `economics.run_compare` (each takes a price deck of its own, `prices=`, for that run alone), `economics.get`, `economics.set` |
| Econ models | `models.list`, `models.get`, `models.delete`, `models.set_price`, `models.set_expense`, `models.set_tax`, `models.set_diff`, `models.set_shrink_yield`, `scenarios.list`, `scenarios.create`, `scenarios.set`, `scenarios.delete`, `well_models.get`, `well_models.set`, `capex.get`, `capex.set`, `capex.delete`, `interest.get`, `interest.set` |
| Files | `export` (the Oneline and Financial Model workbooks, the Detail CSV, the cash flow report as a PDF, and table files), `snapshot` (a version to go back to), `screenshot` |
| Databases | `database.inspect` (an ARIES database's scenarios), `database.convert` (an Obsidian database from it), `database.open` |
| The app | `status`, `state`, `mode`, `window.open`, `window.close`, `describe`, `cancel` |

How it behaves:

- **Arguments are passed by keyword**, named as Obsidian names them. Each call's docstring is Obsidian's own help for it: the arguments, what it changes and an example. [`AGENTS.md`](https://github.com/UpstreamEdge/upstream_edge/blob/main/AGENTS.md) collects the rules a script should follow.
- **What is public** is what `from upstream_edge.obsidian_api import ...` offers (its `__all__`) and the methods and attributes this README and the docstrings name. The modules under it (`app`, `jobs`, `tables`) and their other names may change in any release.
- **Where Obsidian is**: `app.state()` answers which database is open (`database`, `database_path`), its `well_count`, the `mode`, and how many wells are selected and shown. `app.status()` answers only how long Obsidian has been running and how many calls it has answered.
- **Six calls answer rows, as a `Table`**: `wells.list`, `wells.production`, `economics.run`, `economics.run_cashflow`, `economics.run_compare` and `forecast.volumes`. Read it with `records()`, `column(name)`, `to_df()` (with pandas installed) or a loop; `fields` names the columns, `len(table)` counts the rows and `result` holds what came with them (`skipped`, `missing`, the picks a run was made with). A unit is the end of a field's name (`npv10_usd`, `eur_oil_bbl`). A table over 1,000,000 cells (rows times columns) comes through a temporary file by itself, deleted once it is read. To keep the rows, pass `path="C:/out/oneline.csv"` (and `overwrite=True` in a script that runs again): the `Table` reads the file the same way, and only `table.rows` is then empty. A file at the path you gave is always complete. `economics.run_compare` takes no `path` and at most 10,000 wells a call.
- **Every other call answers a dict**, with the keys its docstring lists under Returns: `app.forecast.get(model=.., wells=..)["segments"]`, `app.capex.get(model=.., wells=..)["wells"]`, `app.models.get(kind=.., name=..)["segments"]`. `forecast.get` answers up to 1,000,000 cells (100,000 rows); for more, pass `path=` and read the file.
- **Try a model for one run without saving it**: `app.economics.run(wells=.., expense_model="LOW LOE")` runs every well with that expense model in place of the one each well is assigned. `tax_model`, `diff_model`, `shrink_yield_model`, `price_model` and `forecast_model` work the same way, on `run`, `run_cashflow` and each case of `run_compare`. Nothing in the database changes.
- **Price cases without price models**: `app.economics.run(wells=.., prices=[{"start_date": "2000-01-01", "oil": 65.0, "gas": 3.5, "ngl": 22.0}])` runs the wells on a deck sent with the call, and nothing is saved. `prices` works on `economics.run`, `economics.run_cashflow`, a case of `economics.run_compare` and `export`, and takes the segments `models.set_price` takes. Start the first segment at or before the run's effective date (a deck pays $0 before it), and name `prices` or `price_model`, not both. Prices are in dollars (oil and NGL -500 to 500 $/bbl, gas -50 to 50 $/Mcf), so a deck typed in cents is refused. A deck replaces the whole price model, NGL included: to change only oil, read the scenario's deck with `models.get(kind="price", name=..)` and send it back with the oil changed.
- **NPV at any discount rate**: `app.economics.run_cashflow(wells=.., period="yearly_calendar", discount_rate=0.08)` answers `discounted_cash_flow_usd`, and its sum is the NPV at 8%. The Oneline carries its own fixed rates (`npv10_usd` and the others).
- **A model field can be read per well.** `models.get` answers `field_refs` when a model's fields read a well attribute column, as the expense models of a converted ARIES database usually do. The number in `segments` is then only the fallback for a well with no value in the column, so writing new numbers with `models.set_expense` does not change what those wells are charged. To change it, change the column's values (`obsidian_db`'s `set_well_attribute`), or write the model with `field_refs=[]` to make every field a plain number again.
- **Net or gross is the ribbon's switch.** Every economics number is NET (each well's interests) or GROSS (grossed up) by the NET / GROSS switch on Obsidian's Economics ribbon when the call was made. No call sets it; every run's result says which it ran in (`table.result["calc_mode"]`, `"net"` or `"gross"`), so check it before reporting a number.
- **A run's columns are the same on every database.** `economics.run` and `economics.run_cashflow` always answer `net_condensate_bbl`, `bfit_cash_flow_usd` and `federal_tax_usd`: condensate is 0 for a well with none, and in a before-tax run the federal tax is 0 and `bfit_cash_flow_usd` equals `net_cash_flow_usd`.
- **`economics.run_compare` answers each metric four ways**: `npv10_usd_a`, `npv10_usd_b`, `npv10_usd_delta` (b minus a) and `npv10_usd_delta_pct`. A well with economics in only one case has `reason` (a code, such as `economics_failed`) and `message` (the sentence, which names the case); both are `None` for a well in both.
- **`economics.run` answers a totals row**: `table.totals()` is a dict keyed by field name (`table.totals()["npv10_usd"]`). `table.result["totals"]` holds the same row as a list aligned with `table.fields`; read it through `totals()`. Money and volumes are summed, `life_years` is the longest, and a column that is not a sum (`irr`, `roi`, the payouts) is `None`.
- **Long work runs as a job** (economics, auto-forecast, exports, snapshots). The call waits for it, with no limit unless you set `app.job_timeout` (seconds; `JobTimeoutError` after that, and the job keeps running). `app.economics.run.start(wells=..)` returns the `Job` instead: `job.wait()`, `job.status()`, `job.cancel()`. Obsidian keeps a finished job's result for 10 minutes and only the newest 100, so wait for a job before starting many more. Obsidian runs one job at a time and answers four connections at once, so send one call at a time from one `App`.
- **A refusal is an error named for what to do next.** `FixRequestError`: the request is wrong, and `error.detail` names the argument and the values it accepts. `AskUserError`: only the person at the screen can fix it (no database open, a read-only database). `AcknowledgeError`: Obsidian wants a warning accepted first. Every error is an `ObsidianApiError`, and `error.message` is a sentence for a person. Import the classes from `upstream_edge.obsidian_api` (`from upstream_edge.obsidian_api import FixRequestError, AskUserError`) and catch the one you can act on rather than a bare `Exception`. Four errors are not refusals: `NotRunningError` (no Obsidian is running as this Windows user, or its Local API is off), `ConnectionLostError` (the answer never came; send the call again with `request_id=error.request_id` and it does not run twice), `SeveralRunningError` (connect with `database=` or `pid=`) and `ApiVersionError` (update the older of the library and Obsidian). Each class's docstring says what to do.
- **It waits where a person would.** A call made while Obsidian recalculates or loads waits up to `wait_ready` seconds, and a call that needs another screen switches to it; `app.switches` lists each switch made. For a script that runs while an engineer works in Obsidian, connect with `switch_mode=False`: a call that needs another screen then raises `SwitchModeError` in place of switching. A call whose own job is to change what is on screen still does (`wells.select`, `wells.show_only`, `wells.clear`, the filters, `forecast.show`, `economics.set`, `mode`, `window.open`), so leave those out of such a script.
- **It stays with one database.** A script is for the database open when it connected, or the one named in `App.connect(database="field.obsdb")`. A script can also connect while no database is open and open one itself (`app.database.open`); its calls are then for that one. If the engineer opens another, the next call is refused and nothing is changed. A script that connects with no database open and opens none itself is held to none, so name the database (`database=`) in a script that writes.
- **Wells are named the same way in most calls**: `wells={"set": "all"}` (or `"shown"` or `"selected"`, the well table's), `{"ids": [..]}`, or a plain list of ids. `wells.production` and `wells.interests` take ids only, up to 2,000 a call, and `wells.production` needs both `from_month` and `to_month`; for more wells, loop in chunks of 2,000. `forecast.volumes` takes at most 200 wells a call and needs `model=`. `app.wells.list().column("prop_id")` is every id.
- **A forecast model exists once a forecast is saved on it**, so there is no empty model to create. `forecast.run(model=.., wells=.., replace_existing=.., secondary=.., save=True, new_model=True)` starts a model with the wells the run fits, `forecast.set(model=.., segments=.., new_model=True)` starts one from segments, and `forecast.copy` starts one that holds every well's forecast from another model. Without `new_model`, a run or a set writes only to a model that exists. Every `forecast.run` needs `replace_existing` and `secondary` (`"coupled"` derives gas and water from fitted ratios, `"independent"` fits each phase to its own history). No call lists the forecast models (`app.models.list(kind=..)` lists the econ models: price, expense, tax, diff, shrink_yield, capex and interest): `app.selection()["forecast_model"]` is the one on the Forecast screen, each scenario in `app.scenarios.list()` names its own, and a wrong name is refused with every name in `error.detail["choices"]`. The one exception is `scenarios.set(name=.., forecast_model=..)`: a scenario may be set up before its forecasts are run, so a model with no forecasts yet is accepted with a warning that names it.
- **After a saved auto-forecast, read `fitted` and `skipped`.** `fitted` is the wells written. `skipped` is each well left out and why: an undeveloped well keeps its type curve, and a well with no production has nothing to fit. `saved` is true when the run wrote at least one well's forecast, so a save that fit no well answers `saved` false. A saved run answers no segments; `forecast.get` reads the numbers it fit.
- **`fit_window` is one month for the whole call.** To fit each well from its own month, make one call per well; each call adds its well and keeps the others. Pass `new_model=True` until a call answers `created` true, then leave it out. A `before` fit's forecast starts at that month. A well whose production ends before a `from` month is left out (`skipped`, reason `no_production`), never fit on its full history.
- **`cutoff` fits a well on its production before a date**, as the Forecast screen's backtest does: `forecast.run(model=.., wells=.., replace_existing=.., secondary=.., cutoff="2025-07-01")`, the first day of a month. Without it every run fits the whole history, whatever backtest cutoff the screen has on. With cohort guidance on, the cutoff must be the screen's backtest cutoff, or pass `cohort_guidance=False`. For a plain hindcast on any month, use `fit_window={"side": "before", "month": "2025-07"}`.
- **Reschedule an undeveloped well with `schedule`** (reserve category DUC, PUD, PROB, POSS or LOC), never with `forecast.set` and `capex.set` one at a time. `app.schedule.shift(wells=.., months=6)` (or `days=`) moves each well's spud, completion and first production dates, and with them every forecast model's segments and every capex model's lines, in one write. `app.schedule.set(values=[{"prop_id": .., "first_production_date": "2028-01-01"}])` puts a well on a date; a date not sent keeps its gap to the one sent. To undo, save the `schedule.get` rows first and send them back: exact after one move, and after several also save and send back the `forecast.get` and `capex.get` rows. Both answer `written`, `rows` and `skipped` (a developed well is never moved), and warn `before_effective_date` when capital now falls before the run's effective date, where economics leave it out.
- **A file goes in a folder that exists, outside the database's folder.** A `path=` for a table, an export or a screenshot is refused inside the open database's folder or below it, and Obsidian does not create the folder.
- **A type curve is fit from analog wells, saved, then applied.** `app.type_curves.run(name="ACREAGE P50", wells=analogs, pxx=50, normalization={"lateral_length_ft": 10000})` fits oil, gas and water from the analogs and answers the curves without saving; add `save=True` to save them (`pxx=10` is a high curve, `pxx=90` a low one). `type_curves.apply(name=.., wells=.., forecast_model=.., new_model=True)` writes a saved curve onto wells as their forecast, and for an undeveloped well also moves its first production date to the curve's start. `type_curves.get()` reads the saved curves.
- **`export` takes the picks `economics.run` takes.** `app.export(output="oneline", path=.., wells=.., scenario="STRESS")` writes the STRESS file without moving the ribbon; `forecast_model`, `price_model`, `expense_model`, `tax_model`, `diff_model`, `shrink_yield_model`, `run_settings` and `effective_date` work the same way. With no pick the file is the ribbon's, and the result always names the picks the file holds. The Economics outputs are `oneline` and `financial_model` (workbooks), `detail` (a CSV, one row per well per month) and `cashflow` (the report as a PDF; for the monthly numbers as a table, use `economics.run_cashflow`, a `Table` or a CSV with `path=`). A table output such as `header` is written as the file holds it and takes no pick.
- **Filter the well table by a column**: `app.wells.add_filter(column="county", op="equals", value="MIDLAND")` adds a filter chip, as the window's Add Filter does, and answers how many wells show. A second call narrows the first. `wells.remove_filter(id=..)` takes one chip off and `wells.clear_filters()` all of them. After it, `wells={"set": "shown"}` on any call means the filtered wells. It filters by the header columns and WellAttributes; for a computed column (an EUR, `npv10_usd`) read `wells.list`, pick the ids in the script and call `wells.show_only`.
- **Rates are fractions and interests are percents.** Tax rates, the gas shrink and a `FRACTION` differential are fractions (0.046, 0.92, 0.9); `wi_pct` and `nri_pct` are percents (75.0). Expenses are entered gross: a run charges the fixed amount and the variable rates times each well's working interest, the variable rates on wellhead volumes (gas before shrink). The NGL yield is per MMcf of wellhead gas, and ad valorem tax is on revenue before severance tax is taken off.
- **A write is in the file when its call answers.** There is no save call, and `upstream_edge.obsidian_db` reads the change at once, also while Obsidian has the database open. No call closes a database: to run a script again from a clean start, copy the original to a new file name and open that one, and never copy over a file Obsidian has open.
- **A delete asks first.** `models.delete`, `scenarios.delete`, `capex.delete` and `wells.delete` raise `AcknowledgeError` with what the delete moves. Send the call again with `acknowledge=error.detail["acknowledge"]`, or pass the code up front (`acknowledge=["delete_scenario"]`) when the delete is what the script is for. `wells.delete(wells=[..])` takes ids only and removes each well with everything that hangs off it: production, forecasts, interests, capex and its own econ models. Nothing brings a deleted well back but a snapshot, so call `app.snapshot()` first.
- **Obsidian's warnings are Python warnings** (`ObsidianApiWarning`). The call did its work, and the warning says what to look at: for example, wells assigned an interest model they have no interest on.
- **A DataFrame's columns are typed** by the table's `field_types`, whatever the values: numbers are `float64`, dates and months are pandas dates (a month is its first day), booleans are pandas' nullable `boolean`, and text stays text with `None` for an empty cell, so a `prop_id` made of digits keeps its leading zeros. In `rows`, `records()` and `column()` a date stays text (`2026-03-01`). With a pandas older than 2.2.2, install `numpy<2` beside it. In Jupyter, `await asyncio.to_thread(app.economics.run_cashflow, wells=.., period="monthly")` keeps the notebook live during a long call.
- **A snapshot is a copy, and no call restores one.** `app.snapshot()` answers the copy's `path`, in the `_Archive` folder beside the database, and Database mode lists it as a version. The file stays there and becomes the open database's Parent, and no API call removes it, so after a snapshot taken for a test write, tell the user its path. `app.database.open(path=snapshot["path"])` opens the copy itself; the original file stays as the script left it. No `obsidian_api` call deletes a forecast model or a type curve, so a script that makes them cannot take them out again while Obsidian has the database open: take the snapshot first. (On a file Obsidian does not have open, `obsidian_db`'s `delete_forecast(model=.., confirm=True)` removes a forecast model.)
- **A script nobody watches** (Windows Task Scheduler). Obsidian must already be open as the same Windows user, signed in (`app.state()["signed_in"]`), with the Local API on and the database open: `App.connect` never starts it, and raises `NotRunningError` at once when there is none. Set `app.job_timeout`, pass `overwrite=True` with every `path=`, let an error you do not handle end the script (the task's history shows its message), and set `PYTHONUTF8=1` when the output goes to a log file.
- **Under a type checker** (Pylance, pyright) a deck, segments or a well pick held in a variable is seen as a plain `dict` and flagged, though it runs. Annotate it with the client's own type: `from upstream_edge.obsidian_api.types import PriceSegmentInput`, then `deck: list[PriceSegmentInput] = [{..}]`, where a date may be a `datetime.date` or `YYYY-MM-DD` text. The same module has `SegmentInput` (forecast segments), `CapexItemInput`, `InterestSegmentInput`, `ExpenseSegmentInput`, `TaxSegmentInput`, `DiffSegmentInput`, `CasePicks` (a case of `run_compare`), `WellPickSet` and `WellPickIds` (`wells=`) and `FitWindowInfo`; a list of phases is `list[Literal["oil", "gas", "water"]]`. A misspelled key is then caught before the script runs. A call also takes rows as a read answered them (`PriceSegment` from `models.get`, `ScheduleRow` from `schedule.get`), so they can be sent straight back.

### From an ARIES database to the value of each forecast

One script, start to finish: convert an ARIES database, read the production, save auto-forecast variations as forecast models, show them on the Forecast screen, load a price deck, and compare what each forecast is worth.

```python
from upstream_edge.obsidian_api import App

with App.connect(caller="forecast_options.py") as app:  # Obsidian is running; no database has to be open
    # 1. Convert the ARIES database and open the result. The new database is written beside
    #    the ARIES file and never replaces one that is there.
    converted = app.database.convert(path="C:/deal/Field.accdb")
    app.database.open(path=converted["database_path"])
    base = converted["forecast_model"] or "MAIN"  # the forecast model the ARIES forecasts are on
    for warning in converted["warnings"]:  # what the conversion wants looked at; each has a message
        print(warning["table"], warning["well_count"], "wells:", warning["message"])

    # 2. Monthly production, to look for shut-ins, recompletions and bad months. A month
    #    the database has no row for is left out, not zero.
    ids = app.wells.list().column("prop_id")
    producing: set[str] = set()
    for first in range(0, len(ids), 2000):  # wells.production takes up to 2,000 ids a call
        production = app.wells.production(wells=ids[first : first + 2000], from_month="1900-01", to_month="2100-12")
        producing.update(production.column("prop_id"))
    wells = sorted(producing)[:3]  # the wells your review picks

    # 3. One forecast model per variation, each started by its own saved run and holding
    #    the wells that run fits.
    variations = {
        "LOW B": {"b_factor_max": 0.8},
        "HIGH B": {"b_factor_min": 1.0},
        "FROM 2023": {"fit_window": {"side": "from", "month": "2023-01"}},
    }
    for model, settings in variations.items():
        run = app.forecast.run(model=model, wells=wells, save=True, new_model=True, replace_existing=True, secondary="coupled", **settings)
        print(model, "wrote", run["fitted"], "left out", run["skipped"])

    # 4. On screen: one well, one model selected, the others drawn behind it.
    app.wells.select(wells=wells[:1])
    app.forecast.show(model="LOW B", background_models=["HIGH B", "FROM 2023", base])
    app.screenshot(path="C:/review/forecast_options.png")  # a folder that exists, not the database's own

    # 5. Economic inputs, in a scenario of their own.
    #    The deck starts in 2000 because a deck pays $0 before its first start_date.
    app.models.set_price(name="REVIEW DECK", segments=[{"start_date": "2000-01-01", "oil": 68.0, "gas": 3.4, "ngl": 24.0}])
    app.scenarios.create(name="REVIEW", copy_from=converted["default_scenario"])
    app.scenarios.set(name="REVIEW", forecast_model="LOW B", price_model="REVIEW DECK")

    # 6. What each forecast model is worth against the first.
    for model in ["HIGH B", "FROM 2023", base]:
        compared = app.economics.run_compare(wells=wells, a={"scenario": "REVIEW"}, b={"scenario": "REVIEW", "forecast_model": model})
        total = compared.totals()
        print(model, total["npv10_usd_b"], "against", total["npv10_usd_a"], "difference", total["npv10_usd_delta"])
```

- `database.convert` writes the new database beside the ARIES file and is refused when one is already there. `database.inspect` tells you first (`database_exists`) and lists the scenarios it would convert. The converted forecasts are on `converted["forecast_model"]`, which is often not `MAIN`.
- Each of `converted["warnings"]` has a `message` to read, written in plain characters. A well or model name inside one is as the database holds it. If a name has a character your console cannot print and the script's output is piped on Windows, run Python in UTF-8 mode (`PYTHONUTF8=1`).
- With one well selected, `forecast.show` draws each background model as its own labeled line. With several selected it draws their sum.
- Interests and capital are each well's own rows on a named model (`interest.set`, `capex.set`). Write them before `well_models.set` assigns that model: a well assigned an interest model it has no row on runs at zero, and the call warns. A well has no abandonment cost on a new capex model until `capex.set(wells=.., model=.., abandonment=..)` writes one.
- `forecast_model=` on `economics.run`, or on a case of `run_compare`, values a forecast model without changing the scenario.

Which of the two to use: while Obsidian has a database open, change it through `obsidian_api`. Use `obsidian_db` for a file Obsidian does not have open, and for what the app has no call for, such as loading production or adding wells. Obsidian notices a change made to its open file and reads it in, and the next `obsidian_api` call waits until it has, so a script needs no sleep between the two.

The package and Obsidian do not have to be the same age. `app.call("verb", action="..", ..)` reaches a call newer than this package, and a `ContractChangedWarning` says when a call this package knows has changed in Obsidian. What a newer Obsidian only adds never warns.

### Without Python

Any program that speaks HTTP can call the Local API: PowerShell, curl, C#, a scheduled task. This package does nothing a program cannot do itself, in four steps.

1. **Find Obsidian.** Each running Obsidian with the Local API on keeps a file `%LOCALAPPDATA%\UpstreamEdge\Obsidian\app_api\app_api.<pid>.json` with its `port` and a `token`, and `pid`, `api_version`, `obsidian_version` and `started`. Both change at every launch and every time the switch is turned on, so read the file each time a script starts. Obsidian holds the file open while it runs: open it for reading with read and write sharing, or Windows refuses. A file left by an Obsidian that crashed is removed at its next launch; it is one you can open for writing.
2. **Call it.** `POST http://127.0.0.1:<port>/v1` with the header `Authorization: Bearer <token>`, `Content-Type: application/json`, and the call as a JSON object sent as UTF-8 bytes. The verb and its arguments are named as in this package: `app.wells.list(columns=["operator"])` is `{"verb": "wells", "action": "list", "columns": ["operator"]}`. Add `"caller"` with your script's name; Obsidian's Settings window and log show it. `{"verb": "describe"}` answers every verb with its arguments and help.
3. **Read the reply.** `"status": "done"` carries `result`. `"status": "accepted"` carries a `job` id: ask `GET /v1/jobs/<job>?wait=30` (at most 60 seconds a request) until `status` is no longer `running`; then it is `done` with `result`, or not done with `reason` and `message`. A refusal is `"status": "rejected"` with an HTTP status of 400 or more, `reason`, `message`, often `detail`, and `remedy` (what to do: `fix_request`, `wait`, `ask_user`, ...).
4. **Writes.** Put a `request_id` of your own (any text, new for each call) on every call that changes something. If the reply is lost, send the same request with the same id: within ten minutes it does not run twice.

Rules for your own code: write `127.0.0.1`, never `localhost` (it is tried on IPv6 first, 2 seconds a call), and set `NO_PROXY=127.0.0.1`, or curl, `requests` and the like send the call to a proxy, where it fails. The token works only on this computer while that Obsidian runs; keep it out of logs and support emails.

Windows PowerShell 5.1, nothing to install:

```powershell
$ErrorActionPreference = 'Stop'
$files = @(Get-ChildItem "$env:LOCALAPPDATA\UpstreamEdge\Obsidian\app_api\app_api.*.json")
if ($files.Count -ne 1) { throw "$($files.Count) Obsidians are running with the Local API on" }
# Obsidian holds the file open while it runs: open it sharing read and write.
$stream = [IO.File]::Open($files[0].FullName, 'Open', 'Read', 'ReadWrite')
$api = (New-Object IO.StreamReader($stream)).ReadToEnd() | ConvertFrom-Json
$stream.Close()
$base = "http://127.0.0.1:$($api.port)/v1"
$headers = @{ Authorization = "Bearer $($api.token)" }

function Invoke-Obsidian([string]$Json) {
    $bytes = [Text.Encoding]::UTF8.GetBytes($Json)
    Invoke-RestMethod -Method Post -Uri $base -Headers $headers -ContentType 'application/json' -Body $bytes
}

$reply = Invoke-Obsidian '{"verb": "status", "caller": "example.ps1"}'
"$($reply.state.database): $($reply.state.well_count) wells"

$reply = Invoke-Obsidian ('{"verb": "export", "output": "oneline", "wells": {"set": "all"}, "path": ' + (ConvertTo-Json 'C:\Reports\Oneline.xlsx') + ', "overwrite": true, "request_id": "' + [guid]::NewGuid() + '", "caller": "example.ps1"}')
$job = $reply.job
do {
    $reply = Invoke-RestMethod -Uri "$base/jobs/${job}?wait=30" -Headers $headers
} while ($reply.status -eq 'running')
if ($reply.status -ne 'done') { throw "$($reply.reason): $($reply.message)" }
"wrote $($reply.result.path)"

try {
    Invoke-Obsidian '{"verb": "wells", "action": "list", "columns": ["no_such_column"]}' | Out-Null
} catch {
    $refusal = $_.ErrorDetails.Message | ConvertFrom-Json
    "refused: $($refusal.reason): $($refusal.message)"
}
```

`Invoke-RestMethod` raises on a refusal; its body is in `$_.ErrorDetails.Message`.

---

## Working with AI assistants

AI coding assistants — Claude, Cursor, Copilot, and the rest — drive this library well. Point one at your repository and ask it to *"pull last quarter's production for every Permian well into a CSV"* or *"rebuild the STRIP_2026 price deck from this spreadsheet"* and you should get something runnable on the first pass.

A few things make that work:

- **[`AGENTS.md`](https://github.com/UpstreamEdge/upstream_edge/blob/main/AGENTS.md)** ships at the repository root, and inside the installed package as `upstream_edge/AGENTS.md` (`pip show -f upstream-edge` lists it). It's a dense, agent-targeted bootstrap doc — domain glossary, do's and don'ts, common pitfalls, a startup sequence, and an FAQ. One read and the agent is oriented; you don't have to write the prompt yourself.
- **Methods have typed signatures and source docstrings.** Agents can inspect the public API directly instead of guessing table names or row shapes.
- **Errors point at the fix.** Misspell a field and the exception names the method, the bad value, and the valid alternatives when available.
- **Destructive operations need `confirm=True`.** An agent can't quietly wipe data; it has to name the flag.

A reasonable workflow for an agent: read `AGENTS.md`, open the database, then do its work inside a `transaction()`.

---

## License

Apache License 2.0. See `LICENSE`.

---

## Contributing

Issues and pull requests are welcome.
