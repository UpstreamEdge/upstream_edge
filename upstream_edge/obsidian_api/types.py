"""The shapes of the arguments and the results, as TypedDicts.

Each is named as the contract names it (`CapexItem`, `PriceSegment`,
`EconomicsRunResult`), so a name here is the name in `describe` and in the
documentation. A result is one of these dicts as the app answered it; an
argument takes one, or a dataclass with the same field names. Where an
argument and a result of one name are written differently, the argument's
type is `<name>Input`.

Generated from Obsidian's API contract (814bc0719db6ca90). Not edited by hand.
"""

import datetime
from collections.abc import Sequence
from typing import Any, Literal, NotRequired, TypedDict

from .app import Dataclass

__all__ = [
    "ActionIndex",
    "ActionInfo",
    "ArgInfo",
    "AutoSettingsInfo",
    "CancelResult",
    "CapexDeleteResult",
    "CapexItem",
    "CapexItemInput",
    "CapexResult",
    "CapexSetResult",
    "CasePicks",
    "CashflowResult",
    "Common",
    "CompareCaseInfo",
    "CompareMetricInfo",
    "ConversionReviewItem",
    "ConversionWarning",
    "ConvertedScenario",
    "DatabaseConvertResult",
    "DatabaseInspectResult",
    "DatabaseOpenResult",
    "DescribeResult",
    "DetailKeyInfo",
    "DiffModel",
    "DiffModelSetResult",
    "DiffSegment",
    "DiffSegmentInput",
    "EconomicsCompareResult",
    "EconomicsResult",
    "EconomicsRunResult",
    "EconomicsSetResult",
    "EnvelopeSchemas",
    "ExampleInfo",
    "ExpenseModel",
    "ExpenseModelSetResult",
    "ExpenseSegment",
    "ExpenseSegmentInput",
    "ExportInfo",
    "ExportResult",
    "FieldInfo",
    "FieldRef",
    "FieldRefInfo",
    "FilterInfo",
    "FitWindowInfo",
    "ForecastCopyResult",
    "ForecastGetInlineResult",
    "ForecastGetResult",
    "ForecastRunResult",
    "ForecastSetResult",
    "ForecastShowResult",
    "ForecastVolumesResult",
    "InterestResult",
    "InterestSegment",
    "InterestSegmentInput",
    "InterestSetResult",
    "ModeResult",
    "ModelNames",
    "ModelsDeleteResult",
    "ModelsListResult",
    "NormalizeLateralLengthFt",
    "PhaseSkipped",
    "PriceModel",
    "PriceModelSetResult",
    "PriceSegment",
    "PriceSegmentInput",
    "ReasonInfo",
    "RemedyInfo",
    "ScenarioResult",
    "ScenarioRow",
    "ScheduleGetResult",
    "ScheduleRow",
    "ScheduleSetResult",
    "ScheduleSetRow",
    "ScheduleShiftResult",
    "ScreenshotResult",
    "SegmentInput",
    "SegmentRow",
    "SelectionResult",
    "ShrinkYieldModel",
    "ShrinkYieldModelSetResult",
    "SkippedWell",
    "SnapshotResult",
    "SourceRunSetting",
    "SourceScenario",
    "StatusResult",
    "TaxModel",
    "TaxModelSetResult",
    "TaxSegment",
    "TaxSegmentInput",
    "TypeCurveApplyResult",
    "TypeCurveFitInfo",
    "TypeCurveFitSettings",
    "TypeCurveGetResult",
    "TypeCurvePhaseFit",
    "TypeCurveRow",
    "TypeCurveRunResult",
    "VerbIndex",
    "VerbInfo",
    "WellCapex",
    "WellIds",
    "WellInterest",
    "WellInterestRead",
    "WellInterestsResult",
    "WellListResult",
    "WellModelsResult",
    "WellModelsRow",
    "WellPickIds",
    "WellPickSet",
    "WellProductionResult",
    "WellsDeleteResult",
    "WellsFilterResult",
    "WellsResult",
    "WindowInfo",
    "WindowResult",
]


class ActionIndex(TypedDict):
    """One action in `describe`'s index."""

    action: str
    # The first sentence of the action's help.
    help: str


class ArgInfo(TypedDict):
    help: str
    kind: str
    name: str
    required: bool
    # The allowed values of an `enum` argument.
    values: NotRequired[list[str]]


class ExampleInfo(TypedDict):
    """A request a call can be sent as, copied as is: `verb`, `action` and arguments. Every one
    parses (a test holds them)."""

    help: str
    request: Any


class FieldInfo(TypedDict):
    help: str
    kind: str
    name: str


class ActionInfo(TypedDict):
    action: str
    # `result` (`done` with it) or `job` (`accepted`; the job's `done` carries the result).
    answers: Literal["result", "job"]
    # The arguments of this action beside the verb's own `args` (which every action takes); anything
    # else is refused by name.
    args: NotRequired[list[ArgInfo]]
    # With `schemas: true`: the arguments' JSON Schema (beside `verb`, `action` and the common
    # fields).
    args_schema: NotRequired[Any]
    # What a call changes: `read`, `screen`, `write` or `destructive` (as the verb's). For an action
    # that takes `save`, what it changes without it.
    effect: Literal["read", "screen", "write", "destructive"]
    # An action that takes `save`: what a call with `save: true` changes. Absent for an action with
    # no `save`.
    effect_with_save: NotRequired[Literal["read", "screen", "write", "destructive"]]
    examples: NotRequired[list[ExampleInfo]]
    # Runs without the window on screen. False when it moves the screen, needs a mode or a panel, or
    # reads what only the window holds (the selection, the ribbon's picks, a live run).
    headless: bool
    help: str
    # What a verb is for: `screen`, `compute` or `observe`. Whether an action runs without the
    # window is its own `headless` flag; a `screen` action never does.
    kind: Literal["screen", "compute", "observe"]
    needs: list[str]
    result: list[FieldInfo]
    # With `schemas: true`: the result's.
    result_schema: NotRequired[Any]
    # What it does to the screen: `moves`, `needs` or `none` (as the verb's).
    screen: Literal["moves", "needs", "none"]


class AutoSettingsInfo(TypedDict):
    """{b_factor_min, b_factor_max, decline_min, cohort_guidance, ignore_trailing_zeros, data}: the
    other settings the fit ran with, each under its argument's name: the call's where it sent one
    and the production configuration's otherwise (send the six back to repeat the run). Never the
    session's menu."""

    # The highest b-factor the fit tried.
    b_factor_max: float
    # The lowest b-factor the fit tried.
    b_factor_min: float
    # Fits were guided by the wells' analog cohort: the call's `cohort_guidance`, or true when it
    # sent none.
    cohort_guidance: bool
    # The production the fits read, `monthly_and_daily` or `monthly`: the call's `data`, or monthly
    # and daily when it sent none. In the schema it is the argument's two values, so a typed client
    # can send a run's `settings` back as they are.
    data: Literal["monthly_and_daily", "monthly"]
    # The terminal decline the fits used: effective annual, as a fraction.
    decline_min: float
    # Trailing months and days of no production were left out of the fits: the call's
    # `ignore_trailing_zeros`, or true when it sent none.
    ignore_trailing_zeros: bool


class CancelResult(TypedDict):
    """`cancel`'s result."""

    # false when the job had already ended (its result stands) or cannot be stopped (it runs to its
    # result).
    canceled: bool
    # The job.
    job: str


class CapexItem(TypedDict):
    """One capex line (the library's `CapexItem`)."""

    # Gross dollars (8/8ths).
    cost_gross: float
    # `YYYY-MM-DD`.
    date: str
    # A note on the line; empty when absent.
    description: NotRequired[str]
    # A capex line's job type: the library's `CapexJobType` values.
    job_type: Literal["Drilling", "Completions", "Facilities", "Surface Work", "Pump Repair", "Tubing Repair", "Rod Repair", "Casing Repair", "Other"]


class WellCapex(TypedDict):
    """One well's capex lines and abandonment on a model."""

    # Gross dollars; null when the well has no abandonment row.
    abandonment: float | None
    items: list[CapexItem]
    prop_id: str


class CapexDeleteResult(TypedDict):
    """`capex delete`'s result: how many lines went, and the wells' capex as the database holds it
    after the delete (read back, never echoed)."""

    # The capex lines deleted, over every well named.
    line_count: int
    # Ids not in the open database.
    missing: list[str]
    # The capex model.
    model: str
    # {prop_id, items (empty), abandonment (kept)} per well after the delete, in the order named.
    wells: list[WellCapex]


class CapexItemInput(TypedDict):
    """One capex line (the library's `CapexItem`)."""

    # Gross dollars (8/8ths).
    cost_gross: float
    # `YYYY-MM-DD`.
    date: str | datetime.date
    # A note on the line; empty when absent.
    description: NotRequired[str]
    # A capex line's job type: the library's `CapexJobType` values.
    job_type: Literal["Drilling", "Completions", "Facilities", "Surface Work", "Pump Repair", "Tubing Repair", "Rod Repair", "Casing Repair", "Other"]


class CapexResult(TypedDict):
    """`capex get`'s result."""

    # Ids not in the open database.
    missing: list[str]
    # The capex model.
    model: str
    # {prop_id, items [{date, job_type, cost_gross, description?}], abandonment} per well after the
    # call, in the order named.
    wells: list[WellCapex]


class CapexSetResult(TypedDict):
    """`capex set`'s result: the wells' capex as the database holds it after the write (read back,
    never echoed; the lines and the abandonment cost both, whichever the call sent), and whether the
    call started the model."""

    # The call started the model (no well had a line or an abandonment cost on it); false when it
    # wrote to one that existed.
    created: bool
    # Ids not in the open database.
    missing: list[str]
    # The capex model.
    model: str
    # {prop_id, items [{date, job_type, cost_gross, description?}], abandonment} per well after the
    # call, in the order named.
    wells: list[WellCapex]


class PriceSegment(TypedDict):
    """One price model segment (the library's `PriceModelSegment`)."""

    # $/Mcf.
    gas: float
    # $/bbl.
    ngl: float
    # $/bbl.
    oil: float
    # `YYYY-MM-DD`; the price holds from that month on.
    start_date: str


class PriceSegmentInput(TypedDict):
    """One price model segment (the library's `PriceModelSegment`)."""

    # $/Mcf.
    gas: float
    # $/bbl.
    ngl: float
    # $/bbl.
    oil: float
    # `YYYY-MM-DD`; the price holds from that month on.
    start_date: str | datetime.date


class CasePicks(TypedDict):
    # A differential model every well runs with, in place of each well's own.
    diff_model: NotRequired[str]
    # `YYYY-MM`; the ribbon's when absent.
    effective_date: NotRequired[str | datetime.date]
    # An expense model every well runs with, in place of the one the scenario assigns each well.
    # Nothing is saved or reassigned.
    expense_model: NotRequired[str]
    # A forecast model in place of the scenario's.
    forecast_model: NotRequired[str]
    # A price model in place of the scenario's.
    price_model: NotRequired[str]
    # A price deck of the call's own in place of the scenario's price model: the segments `models
    # set_price` takes. It prices this run and is saved nowhere. Not with `price_model`.
    prices: NotRequired[Sequence[PriceSegmentInput | PriceSegment | Dataclass]]
    # Run settings of the open database; the ribbon's when absent.
    run_settings: NotRequired[str]
    # A scenario of the open database: whose well models the wells run with. The ribbon's when
    # absent.
    scenario: NotRequired[str]
    # A shrink / yield model every well runs with, in place of each well's own.
    shrink_yield_model: NotRequired[str]
    # A tax model every well runs with, in place of each well's own.
    tax_model: NotRequired[str]


class SkippedWell(TypedDict):
    """A well a compute verb left out, and why: a code, and the sentence."""

    # Why, as a sentence, with the particulars.
    message: str
    prop_id: str
    # Why, as a code.
    reason: Literal["not_in_database", "reserve_category", "already_forecast", "no_production", "fit_failed", "no_lateral_length", "economics_failed", "no_cash_flow", "expired_build", "too_few_analogs", "history_too_short", "no_dates", "unchanged", "unknown"]


class CashflowResult(TypedDict):
    """`economics run_cashflow`'s result: cash flow as data. `rows` are aligned with `fields`; one
    row per well and period, wells in the Oneline's order (reserve category, lease, well number),
    each well's periods in order, every period to the end of its life."""

    # Whether the call ran beside the ribbon (any pick of its own).
    beside_ribbon: bool
    # The calculation mode the rows were computed in, net or gross: always the ribbon's NET / GROSS
    # switch when the job started, beside the ribbon too (the call has no pick of its own for it).
    # In gross the money is grossed up and wi_pct, nri_pct read the grossed-up interests (wi_pct
    # 100, nri_pct the well's NRI/WI capped at 100; a month whose WI is 0 keeps its NRI).
    calc_mode: Literal["net", "gross"]
    # How many rows: answered, or written to path.
    count: int
    # The differential model every well was run with, when the call named one; absent otherwise.
    diff_model: NotRequired[str]
    # The discounted column's annual rate, a fraction (0.1 is 10%).
    discount_rate: float
    # The effective date the rows were run with, YYYY-MM: the first period starts there.
    effective_date: str
    # The expense model every well was run with, when the call named one; absent otherwise (each
    # well ran with the one the scenario assigns it).
    expense_model: NotRequired[str]
    # What each column's cells hold, one per field in the fields' order: string, number, boolean,
    # date (a string, YYYY-MM-DD), month (a string, YYYY-MM) or datetime (a string, RFC 3339). Any
    # cell may be null. A CSV file written for a path (where the call takes one) carries no types:
    # each cell there is the text of the inline cell (a number as JSON writes it, true or false, an
    # empty field for null), so read the file's columns by these types, and keep a string column
    # text (a prop_id or an api made of digits is not a number).
    field_types: list[Literal["string", "number", "boolean", "date", "month", "datetime", "unknown"]]
    # The column names: prop_id, rsv_cat, lease, well_number, period (YYYY-MM, or YYYY for a
    # calendar year), start_month, end_month (YYYY-MM), month_count, day_count (how many months and
    # days the period covers, whole numbers); then gross_oil_bbl, gross_gas_mcf (wellhead),
    # gross_water_bbl, net_oil_bbl, net_gas_mcf (sales, after shrink), net_ngl_bbl,
    # net_condensate_bbl, net_water_bbl, revenue_oil_usd, revenue_gas_usd, revenue_ngl_usd,
    # revenue_condensate_usd, revenue_usd, severance_tax_usd, ad_valorem_tax_usd, expenses_usd,
    # capital_usd, abandonment_usd (plugging and abandonment), net_cash_flow_usd,
    # discounted_cash_flow_usd. net_cash_flow_usd is the run's net cash flow as its NPV and the
    # Oneline count it: revenue less severance, ad valorem, expenses, capital and P&A, and in an
    # after-tax (AFIT) run less federal income tax too; discounted_cash_flow_usd is it discounted
    # (its sum is the NPV at discount_rate). Then bfit_cash_flow_usd (the cash flow before federal
    # income tax, P&A included) and federal_tax_usd (0 in a before-tax run), on every run:
    # net_cash_flow_usd = bfit_cash_flow_usd - federal_tax_usd on every row. Money is net of the
    # run's interests (grossed up in a Gross run: calc_mode says which); gross volumes are 8/8.
    # Then, on every run, the expense in its parts: expenses_fixed_usd, expenses_oil_usd,
    # expenses_gas_usd, expenses_water_usd (net, as booked: they sum to expenses_usd to about seven
    # significant digits), gross_expenses_fixed_usd, gross_expenses_oil_usd, gross_expenses_gas_usd,
    # gross_expenses_water_usd (the same parts gross, 8/8, before the working interest), each summed
    # over the period; then the month's facts, monthly periods only (null in a yearly period, empty
    # in the CSV): oil_price_usd_per_bbl, gas_price_usd_per_mcf, ngl_price_usd_per_bbl (the deck's
    # prices before differentials), wi_pct, nri_pct (percents, 75 is 75%, as wells interests answers
    # them; 0 in a month with no interests; the interests the run used, so the grossed-up ones when
    # calc_mode is gross) and projected (true from the month the engine charges expenses from, false
    # before it: the effective date for a producing well that has stored production, the saved
    # forecast's first month for an undeveloped or PDNP well and for a well with no production. It
    # is not whether a month's volumes are forecast: a producing well's stored months from the
    # effective date on are projected true).
    fields: list[str]
    # The forecast model the rows were run with: the call's, else the scenario's.
    forecast_model: str
    # The CSV file written, when the call named one.
    path: NotRequired[str]
    # The periods of the rows: monthly, yearly_calendar or yearly_12_month.
    period: Literal["monthly", "yearly_calendar", "yearly_12_month"]
    # The price model the rows were run with: the call's, else the scenario's. Null when the call
    # sent prices.
    price_model: str | None
    # The call's own price deck as the run read it (by start, each start_date the first of its
    # month): only when it sent one.
    prices: NotRequired[list[PriceSegment]]
    # One row per well and period, each an array of cells aligned with fields; wells in the
    # Oneline's order (reserve category, lease, well number), every period from the effective date
    # to the well's last month (abandonment included), no lumped remainder. The last period is cut
    # at that month: its month_count, day_count and end_month are the span it covers. Absent when
    # written to path.
    rows: NotRequired[list[list[Any]]]
    # The run settings the rows were run with.
    run_settings: str
    # The scenario the rows were run with: the call's, else the ribbon's when the job started.
    scenario: str
    # The shrink / yield model every well was run with, when the call named one; absent otherwise.
    shrink_yield_model: NotRequired[str]
    # [{prop_id, reason, message}] for wells asked for and left out, in the order asked: reason is a
    # code (not_in_database, economics_failed, no_cash_flow, expired_build), message the sentence.
    skipped: list[SkippedWell]
    # The tax model every well was run with, when the call named one; absent otherwise.
    tax_model: NotRequired[str]


class Common(TypedDict, total=False):
    """Arguments any call takes beside its own, all optional. The client fills
    `caller`, `database_id`, `wait_ready` and, for a call that changes something or
    starts a job, `request_id`; one given here is used instead."""

    # A label for the trace (a script name); at most 64 characters, control characters dropped.
    caller: str
    # Echoed on the reply (and on a job's body). A repeat within ten minutes, in the same launch of
    # Obsidian, does not run twice (the newest 100 jobs and the newest 100 writes are remembered): a
    # call that started a job answers that job's accepted again, and a call that changed something
    # and answered done (forecast set and copy, the model, scenario, capex and interest writes, and
    # the screen's moves such as wells add_filter: every action whose effect is screen, write or
    # destructive and that answers a result) answers its original done reply. An id is one call: the
    # same id on another verb, with other arguments, or once another database is open is bad_args on
    # request_id and nothing runs. 1 to 128 bytes, not blank (a UUID). Reads are not remembered
    # (they are safe to repeat).
    request_id: str
    # Names of the window's warnings the caller accepts (a needs_acknowledge reply lists them).
    acknowledge: Sequence[str]
    # The database the call is for: state.database_id as the caller last read it. With another
    # database open the call is refused wrong_database and nothing is done, so a script that names
    # its database never writes to another one the engineer switched to. status and describe answer
    # whatever is open, and database (inspect, convert, open) never checks it: none of the three
    # works on the open database. Absent: no check.
    database_id: str
    # Seconds (1 to 600) the app may hold the call while it is busy or not_ready, running it the
    # frame it can instead of refusing; past that the refusal comes back as usual. Up to 25 s is
    # granted while fewer than three calls are being held; with three held already the call is not
    # held and its refusal comes back at once. A longer wait is cut to under 30 s when two long
    # waits (calls or job polls) are running already. Set the client's read timeout to the wait plus
    # 45 s. A job still runs as a job: this only waits for it to be able to start.
    wait_ready: int


class CompareCaseInfo(TypedDict):
    # The case had picks of its own (run beside the ribbon).
    beside_ribbon: bool
    # The differential model every well was run with, answered only when the case named one; absent,
    # each well ran with the one the scenario assigns it.
    diff_model: NotRequired[str]
    # The effective date (`YYYY-MM`) the case was run with: its own, else the ribbon's at the start
    # of the job.
    effective_date: str
    # The expense model every well was run with, answered only when the case named one; absent, each
    # well ran with the one the scenario assigns it.
    expense_model: NotRequired[str]
    # The forecast model the case was run with: its own, else the scenario's.
    forecast_model: str
    # Null when the call sent `prices`: the rows were priced by that deck.
    price_model: str | None
    # The call's own price deck as the run read it (by start, each `start_date` the first of its
    # month): answered only when it sent one.
    prices: NotRequired[list[PriceSegment]]
    # The run settings the case was run with: its own, else the ribbon's at the start of the job.
    run_settings: str
    # The scenario the case was run with: its own, else the ribbon's at the start of the job.
    scenario: str
    # The shrink / yield model every well was run with, answered only when the case named one;
    # absent, each well ran with the one the scenario assigns it.
    shrink_yield_model: NotRequired[str]
    # The tax model every well was run with, answered only when the case named one; absent, each
    # well ran with the one the scenario assigns it.
    tax_model: NotRequired[str]
    # Wells with economics in this case: the wells its totals are over.
    well_count: int


class CompareMetricInfo(TypedDict):
    """A metric of a comparison."""

    # The key: `<key>_a`, `<key>_b`, `<key>_delta` and `<key>_delta_pct` in `fields`. It is
    # `economics run`'s field of the same name, read from each case's run.
    key: str
    # How the totals row adds it up: `sum`, or `max` (life).
    total: str
    # The unit of its values as the key's suffix writes it: `bbl`, `mcf`, `usd`, or `years`.
    unit: str


class ConversionReviewItem(TypedDict):
    """Something the conversion could not carry over as it was, for an engineer to look at."""

    category: str
    description: str
    well_count: int
    # The wells' ids, sorted, at most 250; empty when only counted.
    wells: list[str]


class ConversionWarning(TypedDict):
    """A warning of the conversion, by the table it is about."""

    message: str
    table: str
    well_count: int
    # The wells' ids, sorted, at most 250; empty when only counted.
    wells: list[str]


class ConvertedScenario(TypedDict):
    """One scenario `convert` wrote."""

    # It is the one `MAIN` mirrors.
    default: bool
    forecast_model: str
    # The scenario's name in ARIES and in the new database (the default one is also `MAIN`).
    name: str
    price_model: str
    # The ARIES run setting it is paired with. Null when none is.
    run_setting: str | None


class DatabaseConvertResult(TypedDict):
    """`database convert`'s result: the conversion report."""

    # Capex lines written.
    capex_line_count: int
    # The Obsidian database written; database open takes it.
    database_path: str
    # The scenario MAIN mirrors and the app opens on.
    default_scenario: str | None
    # Differential models written.
    diff_model_count: int
    # Expense models written.
    expense_model_count: int
    # The default scenario's forecast model, the one the Forecast screen opens on (a converted
    # database keeps its forecasts under models named for the ARIES qualifiers; MAIN may hold none).
    # Null when no forecast was converted.
    forecast_model: str | None
    # Forecast segments written, over every model and phase.
    forecast_segment_count: int
    # {category, description, well_count, wells} per thing the conversion could not carry over as it
    # was, for an engineer to look at; wells are the ids, sorted, at most 250 (empty when only
    # counted).
    manual_review: list[ConversionReviewItem]
    # The ARIES database converted.
    path: str
    # Price models written.
    price_model_count: int
    # The ARIES run setting the STANDARD run settings were made from; null when the database has
    # none.
    run_setting: str | None
    # {name, default, forecast_model, price_model, run_setting} per scenario converted, the default
    # first: default is the one MAIN mirrors; forecast_model and price_model are the models its
    # Obsidian scenario points at, by the names forecast and models take; run_setting is the ARIES
    # run setting it is paired with, or null.
    scenarios: list[ConvertedScenario]
    # The scenarios of the ARIES database left out.
    scenarios_not_converted: list[str]
    # Shrink / yield models written.
    shrink_yield_model_count: int
    # The program the source is from: ARIES.
    source_system: str
    # Tax models written.
    tax_model_count: int
    # Type curves written.
    type_curve_count: int
    # {table, message, well_count, wells} per warning of the conversion, by the Obsidian table it is
    # about; wells as in manual_review. They include the economic conventions of ARIES that Obsidian
    # does not share and what was written in their place.
    warnings: list[ConversionWarning]
    # Wells written.
    well_count: int
    # Wells with an abandonment cost.
    wells_with_abandonment_count: int
    # Wells with a capex line.
    wells_with_capex_count: int
    # Wells with a forecast on any model.
    wells_with_forecast_count: int


class SourceRunSetting(TypedDict):
    """One run setting (setup) of an ARIES database."""

    description: str
    # `YYYY-MM`, as `economics set` takes it; null when the setup states none.
    effective_date: str | None
    name: str


class SourceScenario(TypedDict):
    """One scenario of an ARIES database, as `inspect` ranks it."""

    # The forecast model its forecasts convert to: the first qualifier of its forecast chain. Null
    # when it has none.
    forecast_model: str | None
    name: str
    # Why it ranks where it does, a phrase each.
    notes: list[str]
    # Wells ARIES holds a stored result for under this scenario.
    oneline_well_count: int
    # The price deck most wells reach under it. Null when none is named.
    price_deck: str | None
    # Among the ones `convert` takes when it names none (the ones the window's picker opens with
    # checked).
    recommended: bool
    # The ARIES run setting paired with it. Null when none is.
    run_setting: str | None


class DatabaseInspectResult(TypedDict):
    """`database inspect`'s result: what the scenario picker shows."""

    # Whether a file is already at database_path; convert is refused while one is.
    database_exists: bool
    # Where convert writes the Obsidian database: beside the ARIES database, under its name, as
    # .obsdb.
    database_path: str
    # The run setting convert takes when it names none and the default scenario is paired with none;
    # null when the database has none.
    default_run_setting: str | None
    # The ARIES database read.
    path: str
    # What convert's run_setting takes: {name, description, effective_date (YYYY-MM, or null)} per
    # ARIES run setting (setup).
    run_setting_options: list[SourceRunSetting]
    # {name, recommended, forecast_model, price_deck, oneline_well_count, run_setting, notes} per
    # ARIES scenario, best ranked first. recommended are the ones convert takes when it names none
    # (the ones the window's picker opens with checked); forecast_model is the forecast model its
    # forecasts convert to, price_deck the price deck most wells reach, oneline_well_count the wells
    # ARIES holds a stored result for, run_setting the ARIES run setting paired with it (each null
    # when there is none); notes say why it ranks where it does.
    scenarios: list[SourceScenario]
    # true when the database has no scenario table: the one scenario listed is the most common
    # qualifier of each section.
    scenarios_from_qualifiers: bool
    # Wells (distinct PROPNUMs) it holds.
    well_count: int


class DatabaseOpenResult(TypedDict):
    """`database open`'s result: the database that is open."""

    # The open database's file name: state.database.
    database: str
    # state.database_id: what a later call sends as database_id to say it is for this database. Null
    # when the file's location could not be resolved yet; status answers it once it is.
    database_id: str | None
    # The open database's full path: state.database_path.
    database_path: str
    # How many of them the well table shows: state.shown_count. Fewer than well_count when a column
    # filter set before the open is still on; wells clear_filters shows every well.
    shown_count: int
    # Wells in it.
    well_count: int


class EnvelopeSchemas(TypedDict):
    """With `schemas: true`: the common fields' schema and the reply envelope's."""

    # The fields every verb accepts.
    common: Any
    # `GET /v1/jobs/<id>`'s body: `running`, `done` or `failed`.
    job: Any
    # A call's reply: `done`, `accepted` or `rejected`.
    reply: Any
    # The state block on every authenticated reply.
    state: Any


class ExportInfo(TypedDict):
    # The extensions `path` may carry; the first is the default format.
    extensions: list[str]
    help: str
    # What exporting it needs, in the order checked.
    needs: list[str]
    # Which file `export` writes: the one term for every file the app writes, the Economics outputs
    # and the table dumps alike.
    output: Literal["header", "survey", "monthly", "daily", "interest", "reservoir", "completion", "casing", "perfs", "well_attributes", "oneline", "cashflow", "detail", "financial_model", "forecast", "spacing"]
    # What the call's `wells` is for the output: required (written for a set of wells) or refused (a
    # whole table).
    wells: Literal["required", "refused"]


class DetailKeyInfo(TypedDict):
    always: bool
    help: str
    key: str


class ReasonInfo(TypedDict):
    """One row of `describe`'s reasons table."""

    # The keys its `detail` may carry; `always` ones are on every rejection with it.
    detail: NotRequired[list[DetailKeyInfo]]
    # `wait_ready` has the app hold a call refused with it.
    held: bool
    help: str
    # The HTTP status a rejection with it travels under.
    http_status: int
    # Why a call was rejected. A script branches on this; `message` is for people. A reason this
    # client does not know is read as `unknown` and treated as a generic failure.
    reason: Literal["unauthorized", "bad_request", "bad_args", "unknown_verb", "api_version", "too_many_connections", "not_signed_in", "no_database", "wrong_mode", "modal_open", "read_only", "not_licensed", "expired", "needs_acknowledge", "busy", "timeout", "shutting_down", "job_not_found", "internal", "wrong_database", "needs_step", "not_ready", "canceled", "write_failed", "output_failed", "unknown"]
    # What a client does about a rejection, one per `Reason`: a client raises one error type per
    # remedy, and a script acts on it without reading the message.
    remedy: Literal["wait", "switch_mode", "acknowledge", "fix_request", "prepare", "retry_same_request", "rediscover", "ask_user", "retry_then_ask_user", "stop", "unknown"]
    # The same call, unchanged, may succeed later.
    retry: bool


class RemedyInfo(TypedDict):
    help: str
    # What a client does about a rejection, one per `Reason`: a client raises one error type per
    # remedy, and a script acts on it without reading the message.
    remedy: Literal["wait", "switch_mode", "acknowledge", "fix_request", "prepare", "retry_same_request", "rediscover", "ask_user", "retry_then_ask_user", "stop", "unknown"]


class VerbIndex(TypedDict):
    """One verb in `describe`'s index."""

    # Each action, with the first sentence of its help; empty for a verb without actions.
    actions: NotRequired[list[ActionIndex]]
    # The first sentence of the verb's help.
    help: str
    verb: str


class VerbInfo(TypedDict):
    # For a verb with an `action` argument: what differs by action. The verb-level `kind`, `needs`
    # and `result` are then the defaults, and `answers`, `examples` and the schemas are on each
    # action.
    actions: NotRequired[list[ActionInfo]]
    # A verb without actions: `result` (`done` with it) or `job` (`accepted`; the job's `done`
    # carries the result).
    answers: NotRequired[Literal["result", "job"]]
    args: list[ArgInfo]
    # With `schemas: true`, a verb without actions: its arguments' JSON Schema (beside `verb` and
    # the common fields).
    args_schema: NotRequired[Any]
    deprecated: NotRequired[str]
    # What a call changes: `read` (nothing in the database or on the screen), `screen` (what the
    # window shows), `write` (the database) or `destructive` (the database, removing what only a
    # snapshot brings back). For a verb with actions, the most of its actions'.
    effect: Literal["read", "screen", "write", "destructive"]
    # A verb without actions that takes `save`: `effect` is what the call changes without it (the
    # preview), this is what it changes with `save: true`. Absent for a verb with no `save`.
    effect_with_save: NotRequired[Literal["read", "screen", "write", "destructive"]]
    examples: NotRequired[list[ExampleInfo]]
    # Runs without the window on screen. For a verb with actions, true only when every action does.
    headless: bool
    help: str
    # What a verb is for: `screen`, `compute` or `observe`. Whether an action runs without the
    # window is its own `headless` flag; a `screen` action never does.
    kind: Literal["screen", "compute", "observe"]
    # What the call needs, in the order checked.
    needs: list[str]
    result: list[FieldInfo]
    # With `schemas: true`, a verb without actions: its result's.
    result_schema: NotRequired[Any]
    # What it does to the screen: `moves` (a client switches modes for it), `needs` (it needs a
    # mode, but a client does not switch for it) or `none`. For a verb with actions, the most of its
    # actions'.
    screen: Literal["moves", "needs", "none"]
    verb: str


class WindowInfo(TypedDict):
    help: str
    # The closed list of secondary windows the `window` verb knows.
    name: Literal["forecast_insights", "spatial_forecasting"]
    # What `window open` needs for this window, in the order checked.
    needs: list[str]


class DescribeResult(TypedDict):
    """`describe`'s result: what this build accepts, from the same tables the enum is built on. By
    default the index only (every verb and action with a line of help, about 13 KB); with `full`,
    `verbs` or `schemas` the tables too."""

    # The protocol version.
    api_version: int
    # The fields every verb accepts. Absent in the index.
    common: NotRequired[list[ArgInfo]]
    # The contract's fingerprint (16 hex digits), the same for builds that accept the same requests
    # and answer the same shapes.
    contract: str
    # The outputs `export` writes, each with its formats and needs. Absent in the index.
    exports: NotRequired[list[ExportInfo]]
    # The most forecast segments one call writes: forecast set's segments, and type_curves apply's
    # wells times its phases. A larger write is refused bad_args and goes in several calls, each
    # (well, phase) whole in one of them.
    forecast_segments_max: int
    # Every verb and action with one line of help: {verb, help, actions: [{action, help}]}. Always
    # answered.
    index: list[VerbIndex]
    # The tabular rule's cap: the most cells, rows times columns, a table answers inline (wells
    # list, wells production, forecast get, forecast volumes, economics run, economics
    # run_cashflow); each writes more to a CSV file at path.
    inline_cells_max: int
    # The most ids selection answers in its selected and shown lists (a longer list is left out,
    # ids_omitted true), and the most wells economics run_compare answers. A table's cap is
    # inline_cells_max.
    inline_rows_max: int
    # The mode names. Absent in the index.
    modes: NotRequired[list[Literal["login", "database", "modeling.overview", "modeling.forecast", "modeling.timeline", "modeling.econ_models", "modeling.economics", "modeling.sensitivities", "reservoir", "tour", "analytics"]]]
    # The build.
    obsidian_version: str
    # Every rejection reason: {reason, http_status, retry, held, remedy, detail, help}. Absent in
    # the index.
    reasons: NotRequired[list[ReasonInfo]]
    # What each remedy means: {remedy, help}. Absent in the index.
    remedies: NotRequired[list[RemedyInfo]]
    # The largest request body the listener reads, in bytes. A bigger request is refused bad_request
    # (HTTP 413) before it is read: send a large write in several calls (forecast set replaces only
    # the wells a call names, so batches of wells are safe).
    request_bytes_max: int
    # With `schemas: true`: the common fields' schema and the reply envelope's.
    schemas: NotRequired[EnvelopeSchemas]
    # With full, verbs or schemas: every verb (or the ones named) with kind, headless, screen,
    # needs, args, result fields, what it answers, examples, actions; with schemas, each action's
    # argument and result schemas. Absent in the index.
    verbs: NotRequired[list[VerbInfo]]
    # The windows `window` can open, each with what opening it needs. Absent in the index.
    windows: NotRequired[list[WindowInfo]]


class DiffSegment(TypedDict):
    """One differential model segment (the library's `DiffModelSegment`)."""

    # DOLLAR: $/Mcf added to the gas price; FRACTION: a multiplier on it.
    gas_diff: float
    # A differential's method: the library's `DiffType` values.
    gas_method: Literal["DOLLAR", "FRACTION"]
    # DOLLAR: $/bbl added to the NGL price; FRACTION: a multiplier on it.
    ngl_diff: float
    # A differential's method: the library's `DiffType` values.
    ngl_method: Literal["DOLLAR", "FRACTION"]
    # DOLLAR: $/bbl added to the oil price (negative under it); FRACTION: a multiplier on it.
    oil_diff: float
    # A differential's method: the library's `DiffType` values.
    oil_method: Literal["DOLLAR", "FRACTION"]
    # `YYYY-MM-DD`.
    start_date: str


class FieldRefInfo(TypedDict):
    """A model field that reads each well's own value from a well attribute column instead of the
    number the model stores."""

    # The well attribute column each well's value is read from. A tax rate's column holds percents
    # (4.5 is 4.5%), where a tax segment holds fractions; every other column is in its field's own
    # unit.
    column: str
    # The field's key in that segment (`fixed_monthly`, `sev_tax_oil`, `oil_diff`,
    # `gas_shrink_frac`, ...). `condensate_diff` and `condensate_yield_bbl_mmscf`, which the model's
    # result does not carry, are named too.
    field: str
    # The segment the field belongs to, by its index in `segments` (0 for a shrink / yield model,
    # which has none).
    segment: int


class DiffModel(TypedDict):
    # [{segment, field, column}] for each field of the model that is per-well: every well is charged
    # its own value from that well attribute column (a shared "own values" model, as an ARIES import
    # makes one), and the field's number in the model is only the stored fallback, no well's value.
    # segment is the index in segments (0 for shrink_yield); condensate_diff and
    # condensate_yield_bbl_mmscf, which the result does not carry, are named too; a tax rate's
    # column holds percents (4.5 is 4.5%). Empty when every field is a literal.
    field_refs: list[FieldRefInfo]
    # The model's kind. In a result that carries a model it says which shape the result is: segments
    # for price, expense, tax and diff, the two numbers for shrink_yield.
    kind: Literal["diff"]
    # The model's name.
    name: str
    # price, expense, tax and diff: the model's segments as the database holds them, each shaped as
    # the kind's set_* takes it. A shrink_yield model has none.
    segments: list[DiffSegment]


class DiffModelSetResult(TypedDict):
    """A `models set_*` result: the model as the database holds it after the write (read back, never
    echoed), in the shape `models get` answers for its kind, and whether the call started it."""

    # The call started the model; false when it replaced one.
    created: bool
    # [{segment, field, column}] for each field of the model that is per-well: every well is charged
    # its own value from that well attribute column (a shared "own values" model, as an ARIES import
    # makes one), and the field's number in the model is only the stored fallback, no well's value.
    # segment is the index in segments (0 for shrink_yield); condensate_diff and
    # condensate_yield_bbl_mmscf, which the result does not carry, are named too; a tax rate's
    # column holds percents (4.5 is 4.5%). Empty when every field is a literal.
    field_refs: list[FieldRefInfo]
    # The model's kind. In a result that carries a model it says which shape the result is: segments
    # for price, expense, tax and diff, the two numbers for shrink_yield.
    kind: Literal["diff"]
    # The model's name.
    name: str
    # price, expense, tax and diff: the model's segments as the database holds them, each shaped as
    # the kind's set_* takes it. A shrink_yield model has none.
    segments: list[DiffSegment]


class DiffSegmentInput(TypedDict):
    """One differential model segment (the library's `DiffModelSegment`)."""

    # DOLLAR: $/Mcf added to the gas price; FRACTION: a multiplier on it.
    gas_diff: float
    # A differential's method: the library's `DiffType` values.
    gas_method: Literal["DOLLAR", "FRACTION"]
    # DOLLAR: $/bbl added to the NGL price; FRACTION: a multiplier on it.
    ngl_diff: float
    # A differential's method: the library's `DiffType` values.
    ngl_method: Literal["DOLLAR", "FRACTION"]
    # DOLLAR: $/bbl added to the oil price (negative under it); FRACTION: a multiplier on it.
    oil_diff: float
    # A differential's method: the library's `DiffType` values.
    oil_method: Literal["DOLLAR", "FRACTION"]
    # `YYYY-MM-DD`.
    start_date: str | datetime.date


class EconomicsCompareResult(TypedDict):
    """`economics run_compare`'s result: two cases of the same wells side by side. `rows` (one per
    well) and `totals` are aligned with `fields`: the well's identifying columns once, then per
    metric its value in case a, in case b, b - a and the percent change, then `reason`."""

    # What case a was run with: {scenario, run_settings, effective_date (YYYY-MM), forecast_model,
    # price_model (null when the case sent prices, which prices then answers), beside_ribbon,
    # well_count}, its own picks, else the ribbon's (and the scenario's models) when the job
    # started; well_count is how many had economics. And expense_model, tax_model, diff_model,
    # shrink_yield_model, each only when the case named one for every well.
    a: CompareCaseInfo
    # What case b was run with, as a.
    b: CompareCaseInfo
    # The calculation mode both cases were computed in, net or gross (one for both): always the
    # ribbon's NET / GROSS switch when the job started (a case has no pick of its own for it, so it
    # is never in differs). In gross the net volumes and money are grossed up (WI 100%, NRI the
    # well's NRI/WI capped at 100%; a zero-WI interest left as it is).
    calc_mode: Literal["net", "gross"]
    # The picks that differ between the two runs: of scenario, forecast_model, price_model, prices,
    # expense_model, tax_model, diff_model, shrink_yield_model, run_settings and effective_date.
    differs: list[str]
    # What each column's cells hold, one per field in the fields' order: string, number, boolean,
    # date (a string, YYYY-MM-DD), month (a string, YYYY-MM) or datetime (a string, RFC 3339). Any
    # cell may be null. A CSV file written for a path (where the call takes one) carries no types:
    # each cell there is the text of the inline cell (a number as JSON writes it, true or false, an
    # empty field for null), so read the file's columns by these types, and keep a string column
    # text (a prop_id or an api made of digits is not a number).
    field_types: list[Literal["string", "number", "boolean", "date", "month", "datetime", "unknown"]]
    # The column names: prop_id, api, lease, well_number, rsv_cat; then for each metric <key>_a,
    # <key>_b, <key>_delta (b - a) and <key>_delta_pct (the change as a percent of |a|, null when a
    # is zero or missing); then reason and message, both null for a well with economics in both
    # cases: reason is the code of why the case without it left the well out (economics_failed,
    # expired_build), message the sentence, which names the case. The metrics, each economics run's
    # field of the same name (dollars, bbl, Mcf): life_years; net_oil_bbl, net_gas_mcf, net_ngl_bbl,
    # net_condensate_bbl; eur_oil_bbl, eur_gas_mcf; revenue_usd, severance_tax_usd,
    # ad_valorem_tax_usd, federal_tax_usd (an after-tax run's; 0 before tax), expenses_usd,
    # capital_usd, abandonment_usd, net_cash_flow_usd (the run's, undiscounted: after federal income
    # tax in an after-tax run); npv10_usd, npv15_usd, npv20_usd, npv30_usd, npv40_usd. Volumes and
    # money are net of each run's interests, as the Oneline's (grossed up in a Gross run: calc_mode
    # says which).
    fields: list[str]
    # [{key, unit, total}] for each metric compared: its key (economics run's field of the same
    # name, read from each case's run), its unit as the key's suffix writes it (bbl, mcf, usd,
    # years) and whether its total is a sum or the max (life).
    metrics: list[CompareMetricInfo]
    # One row per well with economics in either case, each an array of cells aligned with fields, in
    # case a's Oneline order (reserve category, lease, well number), then the wells only case b ran.
    # A well in one case only has nulls for the other case, its differences and percents; its reason
    # is the code of why that case left it out and its message the sentence ("no economics in case
    # b: ..."). Both are null otherwise.
    rows: list[list[Any]]
    # [{prop_id, reason, message}] for wells asked for with economics in neither case, in the order
    # asked: reason is a code (not_in_database, or case a's: economics_failed, expired_build),
    # message the sentence, with each case's.
    skipped: list[SkippedWell]
    # The totals, an array aligned with fields: each case's total from its own per-well values
    # (summed, life the longest), so a case's total is its Oneline's; then b - a and the percent of
    # those totals, never a sum of percents. Identifying cells, reason and message are null.
    totals: list[Any]


class EconomicsResult(TypedDict):
    """`economics get`'s result: the ribbon's picks and the lists it offers."""

    # The ribbon's NET / GROSS switch: net (each well's WI and NRI as specified) or gross (WI 100%
    # and NRI at the same NRI/WI ratio, capped at 100%; a zero-WI interest left as it is).
    calc_mode: Literal["net", "gross"]
    # The effective date, YYYY-MM.
    effective_date: str
    # The run settings the ribbon points at.
    run_settings: str
    # What run_settings takes: every run settings of the open database by name, in the dropdown's
    # order.
    run_settings_options: list[str]
    # The scenario the ribbon points at.
    scenario: str
    # What scenario takes: every scenario of the open database by name, in the dropdown's order.
    scenario_options: list[str]


class EconomicsRunResult(TypedDict):
    """`economics run`'s result: the Oneline as data. `rows` are aligned with `fields` (a cell is a
    number, a string, or null where the metric has no value), in the workbook's order (reserve
    category, lease, well number), so a client builds a table from them directly. The tabular rule:
    the rows are answered here up to describe's `inline_cells_max` cells, or written to the CSV file
    `path` names."""

    # Whether the call ran beside the ribbon (any pick of its own).
    beside_ribbon: bool
    # The calculation mode the rows were computed in, net or gross: always the ribbon's NET / GROSS
    # switch when the job started, beside the ribbon too (the call has no pick of its own for it).
    # In gross the net volumes and money are grossed up (WI 100%, NRI the well's NRI/WI capped at
    # 100%; a zero-WI interest left as it is).
    calc_mode: Literal["net", "gross"]
    # How many rows (wells): answered in rows, or written to path.
    count: int
    # The differential model every well was run with, when the call named one; absent otherwise.
    diff_model: NotRequired[str]
    # The effective date the rows were run with, YYYY-MM.
    effective_date: str
    # The expense model every well was run with, when the call named one; absent otherwise (each
    # well ran with the one the scenario assigns it).
    expense_model: NotRequired[str]
    # What each column's cells hold, one per field in the fields' order: string, number, boolean,
    # date (a string, YYYY-MM-DD), month (a string, YYYY-MM) or datetime (a string, RFC 3339). Any
    # cell may be null. A CSV file written for a path (where the call takes one) carries no types:
    # each cell there is the text of the inline cell (a number as JSON writes it, true or false, an
    # empty field for null), so read the file's columns by these types, and keep a string column
    # text (a prop_id or an api made of digits is not a number).
    field_types: list[Literal["string", "number", "boolean", "date", "month", "datetime", "unknown"]]
    # The column names, stable keys with the unit as a suffix (dollars, bbl, Mcf; never thousands):
    # scenario, prop_id, api, rsv_cat, lease, well_number, wi_pct, nri_pct (0 to 100, in the
    # effective month), life_years, irr (a fraction), roi, discounted_roi (at 10%), payout_months,
    # discounted_payout_months (at 10%), npv10_usd, npv15_usd, npv20_usd, npv30_usd, npv40_usd,
    # pvi0, pvi10, pvi15, pvi20, pvi30, pvi40, gross_cum_at_effective_oil_bbl,
    # gross_cum_at_effective_gas_mcf, gross_cum_at_effective_water_bbl (stored production before the
    # effective date; wells list's gross_cum_* are all stored production, so the two differ when the
    # effective date is before the last stored month), gross_oil_bbl, gross_gas_mcf, gross_water_bbl
    # (what the run books from the effective date to the end of life: stored production for the
    # months that have it, the forecast after them), eur_oil_bbl, eur_gas_mcf, eur_water_bbl (the
    # cumulative at the effective date plus what is booked to the economic limit; an effective date
    # after the last stored month leaves the months between in neither, with no warning; wells
    # list's forecast_eur_* run the whole forecast), net_oil_bbl, net_gas_mcf (sales), net_ngl_bbl,
    # net_condensate_bbl (0 for a well with none), net_water_bbl, revenue_usd, severance_tax_usd,
    # ad_valorem_tax_usd, expenses_usd, capital_usd, abandonment_usd, bfit_cash_flow_usd (the cash
    # flow before federal income tax), federal_tax_usd (0 in a before-tax run), net_cash_flow_usd
    # (undiscounted; bfit_cash_flow_usd less federal_tax_usd, so the same number as
    # bfit_cash_flow_usd in a before-tax run). The columns are the same on every run, whatever the
    # wells hold and whatever the run settings. A money or volume field is the sum of run_cashflow's
    # column of the same name over the well's life. A metric with no value is null, never a
    # placeholder number: roi, discounted_roi and the pvi columns for a well with no capital;
    # payout_months and discounted_payout_months for a well with no capital or one that never pays
    # out (a well that earns before its capital is spent answers 0, also when the capital is never
    # paid back); irr for a well with no capital or one whose undiscounted cash flow never returns
    # it. An irr of 1.0 is 100% or more.
    fields: list[str]
    # The forecast model the rows were run with: the call's, else the scenario's.
    forecast_model: str
    # The Oneline workbook's header for each field, index for index (NPV-10% ($M), EUR_OIL (MBBL)):
    # a label to show beside a value, never a key to read by. A column the run's own workbook leaves
    # out (condensate when no well has any, the two tax columns before tax) carries the header it
    # has when the workbook shows it. The workbook shows thousands; the fields here are dollars, bbl
    # and Mcf.
    labels: list[str]
    # The CSV file the rows were written to, when the call named one; absent otherwise.
    path: NotRequired[str]
    # The price model the rows were run with: the call's, else the scenario's. Null when the call
    # sent prices.
    price_model: str | None
    # The call's own price deck as the run read it (by start, each start_date the first of its
    # month): only when it sent one.
    prices: NotRequired[list[PriceSegment]]
    # One row per well, each an array of cells aligned with fields (a number, a string, or null
    # where the metric has no value), in the workbook's order: reserve category, lease, well number.
    # Absent when the rows were written to path.
    rows: NotRequired[list[list[Any]]]
    # The run settings the rows were run with.
    run_settings: str
    # The scenario the rows were run with: the call's, else the ribbon's when the job started.
    scenario: str
    # The shrink / yield model every well was run with, when the call named one; absent otherwise.
    shrink_yield_model: NotRequired[str]
    # [{prop_id, reason, message}] for wells asked for and left out, in the order asked: reason is a
    # code (not_in_database, economics_failed, expired_build), message the sentence.
    skipped: list[SkippedWell]
    # The tax model every well was run with, when the call named one; absent otherwise.
    tax_model: NotRequired[str]
    # The totals over the rows, an array aligned with fields: a money or volume field (a name ending
    # in _usd, _bbl or _mcf) summed, life_years the longest, and null for every other field: the
    # identifying columns, wi_pct and nri_pct, and the ratios irr, roi, discounted_roi, the pvi
    # columns and the payouts, which are not the sum of their wells'. Answered when the rows were
    # written to path too. run_compare's total for a case is this row for the same picks.
    totals: list[Any]


class EconomicsSetResult(TypedDict):
    """`economics set`'s result: `get`'s after the call, and whether the call moved anything."""

    # The ribbon's NET / GROSS switch: net (each well's WI and NRI as specified) or gross (WI 100%
    # and NRI at the same NRI/WI ratio, capped at 100%; a zero-WI interest left as it is).
    calc_mode: Literal["net", "gross"]
    # Whether anything differed and the recalc of every well started; false for a set to where the
    # ribbon already was.
    changed: bool
    # The effective date after the call, YYYY-MM.
    effective_date: str
    # The run settings the ribbon points at after the call.
    run_settings: str
    # What run_settings takes: every run settings of the open database by name, in the dropdown's
    # order.
    run_settings_options: list[str]
    # The scenario the ribbon points at after the call.
    scenario: str
    # What scenario takes: every scenario of the open database by name, in the dropdown's order.
    scenario_options: list[str]


class ExpenseSegment(TypedDict):
    """One expense model segment (the library's `ExpenseModelSegment`)."""

    # AGEBASED: the well's age in months when the segment starts.
    age_months: NotRequired[int]
    # $/well/month.
    fixed_monthly: float
    # When an expense or tax segment starts: the library's `ExpenseModelKind` / `TaxModelKind`
    # values.
    kind: Literal["SIMPLE", "AGEBASED", "DATEBASED"]
    # DATEBASED: `YYYY-MM-DD`, when the segment starts.
    start_date: NotRequired[str]
    # $/Mcf.
    variable_gas: float
    # $/bbl.
    variable_oil: float
    # $/bbl.
    variable_water: float


class ExpenseModel(TypedDict):
    # [{segment, field, column}] for each field of the model that is per-well: every well is charged
    # its own value from that well attribute column (a shared "own values" model, as an ARIES import
    # makes one), and the field's number in the model is only the stored fallback, no well's value.
    # segment is the index in segments (0 for shrink_yield); condensate_diff and
    # condensate_yield_bbl_mmscf, which the result does not carry, are named too; a tax rate's
    # column holds percents (4.5 is 4.5%). Empty when every field is a literal.
    field_refs: list[FieldRefInfo]
    # The model's kind. In a result that carries a model it says which shape the result is: segments
    # for price, expense, tax and diff, the two numbers for shrink_yield.
    kind: Literal["expense"]
    # The model's name.
    name: str
    # price, expense, tax and diff: the model's segments as the database holds them, each shaped as
    # the kind's set_* takes it. A shrink_yield model has none.
    segments: list[ExpenseSegment]


class ExpenseModelSetResult(TypedDict):
    """A `models set_*` result: the model as the database holds it after the write (read back, never
    echoed), in the shape `models get` answers for its kind, and whether the call started it."""

    # The call started the model; false when it replaced one.
    created: bool
    # [{segment, field, column}] for each field of the model that is per-well: every well is charged
    # its own value from that well attribute column (a shared "own values" model, as an ARIES import
    # makes one), and the field's number in the model is only the stored fallback, no well's value.
    # segment is the index in segments (0 for shrink_yield); condensate_diff and
    # condensate_yield_bbl_mmscf, which the result does not carry, are named too; a tax rate's
    # column holds percents (4.5 is 4.5%). Empty when every field is a literal.
    field_refs: list[FieldRefInfo]
    # The model's kind. In a result that carries a model it says which shape the result is: segments
    # for price, expense, tax and diff, the two numbers for shrink_yield.
    kind: Literal["expense"]
    # The model's name.
    name: str
    # price, expense, tax and diff: the model's segments as the database holds them, each shaped as
    # the kind's set_* takes it. A shrink_yield model has none.
    segments: list[ExpenseSegment]


class ExpenseSegmentInput(TypedDict):
    """One expense model segment (the library's `ExpenseModelSegment`)."""

    # AGEBASED: the well's age in months when the segment starts.
    age_months: NotRequired[int]
    # $/well/month.
    fixed_monthly: float
    # When an expense or tax segment starts: the library's `ExpenseModelKind` / `TaxModelKind`
    # values.
    kind: Literal["SIMPLE", "AGEBASED", "DATEBASED"]
    # DATEBASED: `YYYY-MM-DD`, when the segment starts.
    start_date: NotRequired[str | datetime.date]
    # $/Mcf.
    variable_gas: float
    # $/bbl.
    variable_oil: float
    # $/bbl.
    variable_water: float


class ExportResult(TypedDict):
    """`export`'s job result."""

    # An Economics output: whether the file was computed beside the ribbon (the call named a pick of
    # its own); absent for a table.
    beside_ribbon: NotRequired[bool]
    # An Economics output: the calculation mode the file was computed in, net or gross: the ribbon's
    # NET / GROSS switch when the job started (a call has no pick of its own for it). In gross the
    # net volumes and money are grossed up (WI 100%, NRI the well's NRI/WI capped at 100%; a zero-WI
    # interest left as it is).
    calc_mode: NotRequired[Literal["net", "gross"]]
    # The differential model every well was run with, when the call named one.
    diff_model: NotRequired[str]
    # An Economics output: the effective date the file was computed with, YYYY-MM: the call's, else
    # the ribbon's.
    effective_date: NotRequired[str]
    # The expense model every well was run with, when the call named one; absent otherwise (each
    # well ran with the one the scenario assigns it).
    expense_model: NotRequired[str]
    # An Economics output: the forecast model the file was computed with: the call's, else the
    # scenario's.
    forecast_model: NotRequired[str]
    # The output written.
    output: Literal["header", "survey", "monthly", "daily", "interest", "reservoir", "completion", "casing", "perfs", "well_attributes", "oneline", "cashflow", "detail", "financial_model", "forecast", "spacing"]
    # The file written.
    path: str
    # An Economics output: the price model the file was computed with: the call's, else the
    # scenario's. Absent when the call sent prices.
    price_model: NotRequired[str]
    # An Economics output priced by the call's own deck: the deck as the run read it (by start, each
    # start_date the first of its month).
    prices: NotRequired[list[PriceSegment]]
    # An Economics output: the run settings the file was computed with: the call's, else the
    # ribbon's.
    run_settings: NotRequired[str]
    # An Economics output: the scenario the file was computed with: the call's, else the ribbon's
    # when the job started. Always answered for an Economics output and absent for a table, as are
    # run_settings, effective_date, forecast_model and calc_mode; price_model too unless the call
    # sent prices.
    scenario: NotRequired[str]
    # The shrink / yield model every well was run with, when the call named one.
    shrink_yield_model: NotRequired[str]
    # {prop_id, reason, message} per well asked for and left out (reason a code, message the
    # sentence); empty for a table.
    skipped: list[SkippedWell]
    # The tax model every well was run with, when the call named one.
    tax_model: NotRequired[str]
    # An Economics output: wells written; absent for a table.
    well_count: NotRequired[int]


class FieldRef(TypedDict):
    """A model field a `models set_*` makes per-well: every well that runs the model is charged its
    own value from a numeric well attribute column, and the field's number in the segment is kept
    only as the fallback. The shape `models get` answers (`FieldRefInfo`), so a model goes back
    through `set_*` with its references."""

    # A numeric column of the Well Attributes table.
    column: str
    # The field's key in that segment (`ref_fields` lists each kind's).
    field: str
    # The segment, by its index in the call's `segments` (0 for a shrink / yield model).
    segment: int


class FilterInfo(TypedDict):
    """One well-table filter chip."""

    # The column's stable key (`"county"`, `"attr:Vintage"`).
    column: str
    # The chip's id, which `wells remove_filter` takes.
    id: int
    # The chip's text ("County is one of Midland"; "econ_review.py (12)").
    label: str
    # The filter's operator.
    op: Literal["equals", "does_not_equal", "contains", "is_one_of", "greater_than", "less_than"]


class FitWindowInfo(TypedDict):
    # The line's month as `YYYY-MM` (production is monthly).
    month: str
    # Which side of the fit window's line the fit sees.
    side: Literal["before", "from"]


class ForecastCopyResult(TypedDict):
    """`forecast copy`'s result."""

    # The model copied from.
    model: str
    # Segments copied; stored monthly volumes come along and are not counted.
    segment_count: int
    # The new model.
    to_model: str


class SegmentRow(TypedDict):
    """One row of a well's forecast on a model, for one phase: a saved (or, in a preview, fitted)
    segment, or the stored monthly volumes the forecast starts with. A phase's forecast is its rows
    in order of `start`, never one row per phase; a row's identity is `(prop_id, model, phase,
    start, kind)`. `kind` says what a row is. A `decline` row holds the four Arps numbers. A
    `type_curve` row names in `type_curve` the curve that gives the shape, and its four Arps numbers
    are `null`. A `monthly_volumes` row holds in `monthly_volumes` one volume per calendar month
    from `start`, and its Arps numbers and `type_curve` are `null`; the volumes are used as they are
    for the months they cover, and the segments carry the forecast on after the last one."""

    # The Arps b-factor (0 is exponential decline); `null` unless `kind` is `decline`.
    b_factor: float | None
    # Initial effective annual decline, as a fraction (0.65 is 65%); `null` unless `kind` is
    # `decline`.
    decline_init: float | None
    # Terminal effective annual decline, as a fraction; `null` unless `kind` is `decline`.
    decline_min: float | None
    # What one row of a forecast is.
    kind: Literal["decline", "type_curve", "monthly_volumes"]
    # One volume per calendar month from `start` (bbl for oil and water, Mcf for gas); `null` unless
    # `kind` is `monthly_volumes`.
    monthly_volumes: list[float] | None
    # A production phase. Written `oil`, `gas`, `water`; read in any letter case.
    phase: Literal["oil", "gas", "water"]
    # The well's id (a PropID string).
    prop_id: str
    # The initial rate per day (bbl/d oil and water, Mcf/d gas); `null` unless `kind` is `decline`.
    rate_init: float | None
    # `YYYY-MM-DD`; the first day of the first month for stored monthly volumes.
    start: str
    # The type curve the segment follows; `null` unless `kind` is `type_curve`.
    type_curve: str | None


class ForecastGetInlineResult(TypedDict):
    """`forecast get`'s result."""

    # How many rows: answered, or written to path.
    count: int
    # Ids not in the open database.
    missing: list[str]
    # The model read.
    model: str
    # The forecasts' rows: {prop_id, phase, start (YYYY-MM-DD), kind, rate_init (per day),
    # decline_init, b_factor, decline_min (effective annual fractions), type_curve,
    # monthly_volumes}, by well, phase and start; a phase may have several. kind says what a row is.
    # decline: the four Arps numbers. type_curve: type_curve names the curve and the four numbers
    # are null. monthly_volumes: stored monthly volumes (a saved Spatial Forecasting run writes
    # them), one volume per calendar month from start in monthly_volumes (bbl, or Mcf for gas), the
    # other fields null; they are used as they are for the months they cover and the segments carry
    # on after them; set never writes or clears them. Absent when they were written to path.
    segments: list[SegmentRow]
    # Wells with no row on the model for the phases asked.
    without_forecast: list[str]


class ForecastGetResult(TypedDict):
    """`forecast get`'s result."""

    # How many rows: answered, or written to path.
    count: int
    # What each of the file's columns holds, one per field, answered with fields: string, number or
    # date (a string, YYYY-MM-DD), any cell empty for null. monthly_volumes is a string holding a
    # JSON array. Read the file's columns by these types, and keep a string column text (a prop_id
    # made of digits is not a number).
    field_types: NotRequired[list[Literal["string", "number", "boolean", "date", "month", "datetime", "unknown"]]]
    # The file's column names in its order, answered when the call named a path: prop_id, phase,
    # start, kind, rate_init, decline_init, b_factor, decline_min, type_curve, monthly_volumes (a
    # segment's keys). Absent inline, where each row is an object.
    fields: NotRequired[list[str]]
    # Ids not in the open database.
    missing: list[str]
    # The model read.
    model: str
    # The CSV file written, when the call named one; monthly_volumes is a JSON array in its cell.
    path: NotRequired[str]
    # The forecasts' rows: {prop_id, phase, start (YYYY-MM-DD), kind, rate_init (per day),
    # decline_init, b_factor, decline_min (effective annual fractions), type_curve,
    # monthly_volumes}, by well, phase and start; a phase may have several. kind says what a row is.
    # decline: the four Arps numbers. type_curve: type_curve names the curve and the four numbers
    # are null. monthly_volumes: stored monthly volumes (a saved Spatial Forecasting run writes
    # them), one volume per calendar month from start in monthly_volumes (bbl, or Mcf for gas), the
    # other fields null; they are used as they are for the months they cover and the segments carry
    # on after them; set never writes or clears them. Absent when they were written to path.
    segments: NotRequired[list[SegmentRow]]
    # Wells with no row on the model for the phases asked.
    without_forecast: list[str]


class ForecastRunResult(TypedDict):
    """`forecast run`'s job result."""

    # The run started the model (new_model, and saved is true).
    created: bool
    # As asked (YYYY-MM-DD): every fit read only the production months that start before it. Absent
    # when the call named none.
    cutoff: NotRequired[str]
    # The fit window used; absent for the full history.
    fit_window: NotRequired[FitWindowInfo]
    # Wells with at least one phase fit (and written, on a save).
    fitted: list[str]
    # The model fit.
    model: str
    # The phases fit.
    phases: list[Literal["oil", "gas", "water"]]
    # As asked.
    replace_existing: bool
    # True when the run wrote at least one well's forecast to the model. False for a preview, and
    # for a save that fit no well (every well is in skipped).
    saved: bool
    # As asked.
    secondary: Literal["coupled", "independent"]
    # A preview's fitted segments (empty on a save), shaped as forecast get's rows; each is of kind
    # decline.
    segments: list[SegmentRow]
    # {b_factor_min, b_factor_max, decline_min, cohort_guidance, ignore_trailing_zeros, data}: the
    # other settings the fit ran with, each under its argument's name: the call's where it sent one
    # and the production configuration's otherwise (send the six back to repeat the run). Never the
    # session's menu.
    settings: AutoSettingsInfo
    # {prop_id, reason, message} per well left out: reason is a code (not_in_database,
    # reserve_category, already_forecast, no_production, fit_failed), message the sentence.
    skipped: list[SkippedWell]


class ForecastSetResult(TypedDict):
    """`forecast set`'s result."""

    # The call started the model (new_model).
    created: bool
    # The model written.
    model: str
    # The segments written.
    segment_count: int
    # The (well, phase) pairs replaced.
    well_phase_count: int
    # The wells written (PropID strings), in the order first named.
    written: list[str]


class ForecastShowResult(TypedDict):
    """`forecast show`'s result: what the Forecast screen shows after the call."""

    # The models drawn muted behind it after the call, in order; empty when there are none.
    background_models: list[str]
    # Whether the call moved the model or the list; false when the screen already showed both.
    changed: bool
    # The model the Forecast screen shows after the call: selection's forecast_model.
    model: str


class ForecastVolumesResult(TypedDict):
    """`forecast volumes`' result: the monthly volumes the wells' forecasts book, as rows aligned
    with `fields` (the tabular rule): `prop_id`, `month` (`YYYY-MM`), then one column per phase
    asked, `gross_oil_bbl`, `gross_gas_mcf`, `gross_water_bbl` (`run_cashflow`'s names): gross (8/8)
    calendar-month volumes, gas at the wellhead (unshrunk), the first month partial when the
    forecast starts inside it. These are the volumes the economics run books before its economic
    limit, not the Forecast plot's monthly rate series. A cell is null where the well has no
    forecast for the phase, 0 in a month outside a phase's curve."""

    # How many rows: answered, or written to path.
    count: int
    # What each column's cells hold, one per field in the fields' order: string, number, boolean,
    # date (a string, YYYY-MM-DD), month (a string, YYYY-MM) or datetime (a string, RFC 3339). Any
    # cell may be null. A CSV file written for a path (where the call takes one) carries no types:
    # each cell there is the text of the inline cell (a number as JSON writes it, true or false, an
    # empty field for null), so read the file's columns by these types, and keep a string column
    # text (a prop_id or an api made of digits is not a number).
    field_types: list[Literal["string", "number", "boolean", "date", "month", "datetime", "unknown"]]
    # The column names: prop_id, month (YYYY-MM), then one per phase asked: gross_oil_bbl,
    # gross_gas_mcf, gross_water_bbl (run_cashflow's names). Gross (8/8) calendar-month volumes, gas
    # at the wellhead (unshrunk), the first month partial when the forecast starts inside it, stored
    # monthly volumes as booked. These are the volumes the economics run books before its economic
    # limit (the engine's daily curve summed by calendar month), not the Forecast plot's monthly
    # rate series.
    fields: list[str]
    # Ids not in the open database.
    missing: list[str]
    # The model read.
    model: str
    # The CSV file written, when the call named one.
    path: NotRequired[str]
    # One row per well and month, each an array aligned with fields: wells in the order asked,
    # months from the well's first forecast month (or from_month) to its last (the 50-year curve's
    # end, or to_month). A cell is null where the well has no forecast for the phase on the model, 0
    # in a month outside the phase's curve. Absent when written to path.
    rows: NotRequired[list[list[Any]]]
    # Wells with no forecast on the model (neither a segment nor stored monthly volumes) for any
    # phase asked; they have no rows.
    without_forecast: list[str]


class InterestSegment(TypedDict):
    """One interest segment (the library's `InterestSegment`): percents."""

    # 0 to 100.
    nri_pct: float
    # `YYYY-MM-DD`; the interests hold from that month on.
    start: str
    # 0 to 100 (75.0 is 75%).
    wi_pct: float


class WellInterest(TypedDict):
    """One well's interest schedule on a model."""

    prop_id: str
    segments: list[InterestSegment]


class InterestResult(TypedDict):
    """`interest get`'s result."""

    # Ids not in the open database.
    missing: list[str]
    # The interest model.
    model: str
    # {prop_id, segments [{start, wi_pct, nri_pct}]} per well, in the order named.
    wells: list[WellInterest]


class InterestSegmentInput(TypedDict):
    """One interest segment (the library's `InterestSegment`): percents."""

    # 0 to 100.
    nri_pct: float
    # `YYYY-MM-DD`; the interests hold from that month on.
    start: str | datetime.date
    # 0 to 100 (75.0 is 75%).
    wi_pct: float


class InterestSetResult(TypedDict):
    """`interest set`'s result: the wells' schedules as the database holds them after the write
    (read back, never echoed), and whether the call started the model."""

    # The call started the model (every other well at zero, as the editor's New Model does); false
    # when it wrote to one that existed.
    created: bool
    # Ids not in the open database.
    missing: list[str]
    # The interest model.
    model: str
    # {prop_id, segments [{start, wi_pct, nri_pct}]} per well after the call, in the order named.
    wells: list[WellInterest]


class ModeResult(TypedDict):
    """`mode`'s result."""

    # false when the app was already there; nothing changed.
    changed: bool
    # Where the app is after the call: the target, as the reply's state.mode says too.
    mode: Literal["login", "database", "modeling.overview", "modeling.forecast", "modeling.timeline", "modeling.econ_models", "modeling.economics", "modeling.sensitivities", "reservoir", "tour", "analytics"]
    # Where the app was; always a target, so a script switches back with it.
    previous: Literal["login", "database", "modeling.overview", "modeling.forecast", "modeling.timeline", "modeling.econ_models", "modeling.economics", "modeling.sensitivities", "reservoir", "tour", "analytics"]


class ModelNames(TypedDict):
    """One kind's model names."""

    # A kind of econ model.
    kind: Literal["price", "expense", "tax", "diff", "shrink_yield", "capex", "interest"]
    # MAIN first, then by name.
    names: list[str]


class ModelsDeleteResult(TypedDict):
    """`models delete`'s result."""

    # The model is gone.
    deleted: bool
    # The model's kind. In a result that carries a model it says which shape the result is: segments
    # for price, expense, tax and diff, the two numbers for shrink_yield.
    kind: Literal["price", "expense", "tax", "diff", "shrink_yield", "capex", "interest"]
    # The model's name.
    name: str


class ModelsListResult(TypedDict):
    """`models list`'s result: the names by kind."""

    # {kind, names} per kind, MAIN first.
    models: list[ModelNames]


class NormalizeLateralLengthFt(TypedDict):
    # Feet.
    lateral_length_ft: float


class PhaseSkipped(TypedDict):
    """A phase `type_curves run` did not fit, and why."""

    # Why, as a sentence, with the particulars.
    message: str
    # A production phase. Written `oil`, `gas`, `water`; read in any letter case.
    phase: Literal["oil", "gas", "water"]
    # Why, as a code.
    reason: Literal["not_in_database", "reserve_category", "already_forecast", "no_production", "fit_failed", "no_lateral_length", "economics_failed", "no_cash_flow", "expired_build", "too_few_analogs", "history_too_short", "no_dates", "unchanged", "unknown"]


class PriceModel(TypedDict):
    # [{segment, field, column}] for each field of the model that is per-well: every well is charged
    # its own value from that well attribute column (a shared "own values" model, as an ARIES import
    # makes one), and the field's number in the model is only the stored fallback, no well's value.
    # segment is the index in segments (0 for shrink_yield); condensate_diff and
    # condensate_yield_bbl_mmscf, which the result does not carry, are named too; a tax rate's
    # column holds percents (4.5 is 4.5%). Empty when every field is a literal.
    field_refs: list[FieldRefInfo]
    # The model's kind. In a result that carries a model it says which shape the result is: segments
    # for price, expense, tax and diff, the two numbers for shrink_yield.
    kind: Literal["price"]
    # The model's name.
    name: str
    # price, expense, tax and diff: the model's segments as the database holds them, each shaped as
    # the kind's set_* takes it. A shrink_yield model has none.
    segments: list[PriceSegment]


class PriceModelSetResult(TypedDict):
    """A `models set_*` result: the model as the database holds it after the write (read back, never
    echoed), in the shape `models get` answers for its kind, and whether the call started it."""

    # The call started the model; false when it replaced one.
    created: bool
    # [{segment, field, column}] for each field of the model that is per-well: every well is charged
    # its own value from that well attribute column (a shared "own values" model, as an ARIES import
    # makes one), and the field's number in the model is only the stored fallback, no well's value.
    # segment is the index in segments (0 for shrink_yield); condensate_diff and
    # condensate_yield_bbl_mmscf, which the result does not carry, are named too; a tax rate's
    # column holds percents (4.5 is 4.5%). Empty when every field is a literal.
    field_refs: list[FieldRefInfo]
    # The model's kind. In a result that carries a model it says which shape the result is: segments
    # for price, expense, tax and diff, the two numbers for shrink_yield.
    kind: Literal["price"]
    # The model's name.
    name: str
    # price, expense, tax and diff: the model's segments as the database holds them, each shaped as
    # the kind's set_* takes it. A shrink_yield model has none.
    segments: list[PriceSegment]


class ScenarioRow(TypedDict):
    """One scenario."""

    forecast_model: str
    name: str
    price_model: str


class ScenarioResult(TypedDict):
    """`scenarios`'s result: every scenario after the call."""

    # The scenario the call created, set or deleted; absent for `list`.
    name: NotRequired[str]
    # {name, forecast_model, price_model} per scenario, in the dropdown's order.
    scenarios: list[ScenarioRow]


class ScheduleRow(TypedDict):
    """One well's dates, `YYYY-MM-DD`; null where the well has none."""

    # The completion date, `YYYY-MM-DD`.
    completion_date: str | None
    # The first production date, `YYYY-MM-DD`.
    first_production_date: str | None
    prop_id: str
    # The spud date, `YYYY-MM-DD`.
    spud_date: str | None


class ScheduleGetResult(TypedDict):
    """`schedule get`'s result."""

    # Ids not in the open database.
    missing: list[str]
    # {prop_id, spud_date, completion_date, first_production_date} (YYYY-MM-DD, null when the well
    # has none) per well, in the order asked.
    rows: list[ScheduleRow]


class ScheduleSetResult(TypedDict):
    """`schedule set`'s result."""

    # Ids not in the open database; nothing was written for them.
    missing: list[str]
    # Wells whose economics recalculate: every well written.
    recalculated_count: int
    # {prop_id, spud_date, completion_date, first_production_date} (YYYY-MM-DD, null when the well
    # has none) per well written, as the database now holds them, in written's order.
    rows: list[ScheduleRow]
    # {prop_id, reason, message} per well named and not written: reason is a code (reserve_category
    # for a developed well, no_dates for a well with no date to move, unchanged for a well that
    # already has the dates), message the sentence.
    skipped: list[SkippedWell]
    # The wells written, in the order asked.
    written: list[str]


class ScheduleSetRow(TypedDict):
    """One well's dates for `schedule set`: `prop_id` and at least one date. A date left out or null
    is not sent, so a `schedule get` row goes back as it is (its null is a date the well has none
    of)."""

    # `YYYY-MM-DD`; null is a date not sent.
    completion_date: NotRequired[str | datetime.date | None]
    # `YYYY-MM-DD`; null is a date not sent.
    first_production_date: NotRequired[str | datetime.date | None]
    prop_id: str
    # `YYYY-MM-DD`; null is a date not sent.
    spud_date: NotRequired[str | datetime.date | None]


class ScheduleShiftResult(TypedDict):
    """`schedule shift`'s result: `set`'s, and the amount moved by."""

    # The days moved by, as sent; absent when the call sent months.
    days: NotRequired[int]
    # Ids not in the open database; nothing was written for them.
    missing: list[str]
    # The months moved by, as sent; absent when the call sent days.
    months: NotRequired[int]
    # Wells whose economics recalculate: every well written.
    recalculated_count: int
    # {prop_id, spud_date, completion_date, first_production_date} (YYYY-MM-DD, null when the well
    # has none) per well written, as the database now holds them, in written's order.
    rows: list[ScheduleRow]
    # {prop_id, reason, message} per well named and not written: reason is a code (reserve_category
    # for a developed well, no_dates for a well with no date to move, unchanged for a well that
    # already has the dates), message the sentence.
    skipped: list[SkippedWell]
    # The wells written, in the order asked.
    written: list[str]


class ScreenshotResult(TypedDict):
    """`screenshot`'s job result."""

    # Distinct colors in a 64 x 64 sample of the image: a blank or one-color frame has very few.
    distinct_color_count: int
    # The image's height in pixels.
    height_px: int
    # The PNG written.
    path: str
    # The share of the sample (0 to 100) taken by its most common color.
    top_color_pct: int
    # The image's width in pixels.
    width_px: int
    # The window captured.
    window: Literal["main", "forecast_insights", "spatial_forecasting"]


class SegmentInput(TypedDict):
    """One segment `forecast set` writes: `SegmentRow`'s fields, so a decline segment `forecast get`
    answered goes back unchanged; unknown fields are refused. A `type_curve` or `monthly_volumes`
    row is not written by `set` and is refused."""

    # The Arps b-factor (0 is exponential decline).
    b_factor: float
    # Initial effective annual decline, as a fraction.
    decline_init: float
    # Terminal effective annual decline, as a fraction.
    decline_min: float
    # `decline` or absent: `set` writes decline segments.
    kind: NotRequired[Literal["decline"]]
    # Accepted only as null or absent: `set` does not write stored monthly volumes.
    monthly_volumes: NotRequired[None]
    # A production phase. Written `oil`, `gas`, `water`; read in any letter case.
    phase: Literal["oil", "gas", "water"]
    # The well's id (a PropID string).
    prop_id: str
    # The initial rate per day (bbl/d oil and water, Mcf/d gas).
    rate_init: float
    # `YYYY-MM-DD`; one segment per (well, phase, start).
    start: str | datetime.date
    # Accepted only as null or absent: a type-curve segment is assigned in the window.
    type_curve: NotRequired[None]


class SelectionResult(TypedDict):
    """`selection`'s result: what is selected and shown before a script moves anything."""

    # The forecast models the Forecast screen draws muted behind forecast_model, in the Forecast
    # Models window's order; empty when there are none. The list is the session's, not saved with
    # the database, so it may name a model the open database does not have (nothing is drawn for
    # it). forecast show sets both.
    background_models: list[str]
    # The well table's filter chips: {id, column, op, label}, in their order. op is one of equals,
    # does_not_equal, contains, is_one_of, greater_than, less_than; label is the chip's text as the
    # window shows it, to show and never to read by.
    filters: list[FilterInfo]
    # {side: before | from, month: YYYY-MM} when the Forecast plot's fit window is on; absent
    # otherwise.
    fit_window: NotRequired[FitWindowInfo]
    # The forecast model the ribbon points at.
    forecast_model: str
    # true when selected, shown or both were left out because the list is past 10,000 ids (the
    # counts still answer); wells list with set selected or shown and a path writes the ids to a CSV
    # file. false when both lists are here.
    ids_omitted: bool
    # The selected wells among the shown ones, in the table's order (never the order a call sent
    # them). Absent past 10,000 ids, never cut short; ids_omitted is then true, and wells list with
    # set selected and a path writes them.
    selected: NotRequired[list[str]]
    # How many wells are selected.
    selected_count: int
    # The wells the table shows under its filters, in the table's order. Absent past 10,000 ids, as
    # selected.
    shown: NotRequired[list[str]]
    # How many wells the table shows.
    shown_count: int


class ShrinkYieldModel(TypedDict):
    # [{segment, field, column}] for each field of the model that is per-well: every well is charged
    # its own value from that well attribute column (a shared "own values" model, as an ARIES import
    # makes one), and the field's number in the model is only the stored fallback, no well's value.
    # segment is the index in segments (0 for shrink_yield); condensate_diff and
    # condensate_yield_bbl_mmscf, which the result does not carry, are named too; a tax rate's
    # column holds percents (4.5 is 4.5%). Empty when every field is a literal.
    field_refs: list[FieldRefInfo]
    # shrink_yield: the fraction of gas sold after shrink, 0 to 1.
    gas_shrink_frac: float
    # The model's kind. In a result that carries a model it says which shape the result is: segments
    # for price, expense, tax and diff, the two numbers for shrink_yield.
    kind: Literal["shrink_yield"]
    # The model's name.
    name: str
    # shrink_yield: bbl of NGL per MMcf of wellhead gas (before shrink).
    ngl_yield_bbl_mmscf: float


class ShrinkYieldModelSetResult(TypedDict):
    """A `models set_*` result: the model as the database holds it after the write (read back, never
    echoed), in the shape `models get` answers for its kind, and whether the call started it."""

    # The call started the model; false when it replaced one.
    created: bool
    # [{segment, field, column}] for each field of the model that is per-well: every well is charged
    # its own value from that well attribute column (a shared "own values" model, as an ARIES import
    # makes one), and the field's number in the model is only the stored fallback, no well's value.
    # segment is the index in segments (0 for shrink_yield); condensate_diff and
    # condensate_yield_bbl_mmscf, which the result does not carry, are named too; a tax rate's
    # column holds percents (4.5 is 4.5%). Empty when every field is a literal.
    field_refs: list[FieldRefInfo]
    # shrink_yield: the fraction of gas sold after shrink, 0 to 1.
    gas_shrink_frac: float
    # The model's kind. In a result that carries a model it says which shape the result is: segments
    # for price, expense, tax and diff, the two numbers for shrink_yield.
    kind: Literal["shrink_yield"]
    # The model's name.
    name: str
    # shrink_yield: bbl of NGL per MMcf of wellhead gas (before shrink).
    ngl_yield_bbl_mmscf: float


class SnapshotResult(TypedDict):
    """`snapshot`'s job result."""

    # The snapshot file.
    path: str
    # The version's name (<database>_YYYYMMDD_HHMM, with a letter after it when that minute's name
    # is taken), now the open database's Parent.
    version: str


class StatusResult(TypedDict):
    """`status`'s result. The interesting part is the `State` block beside it."""

    # The contract's fingerprint, as describe answers it: a client generated from another contract
    # can tell.
    contract: str
    # Requests answered since Obsidian started.
    request_count: int
    # Seconds since the Local API started.
    uptime_secs: int


class TaxSegment(TypedDict):
    """One tax model segment (the library's `TaxModelSegment`): fractions."""

    # Ad valorem tax, a fraction. The misspelling `ad_valorum_tax` (the name through `upstream-edge`
    # 1.2) is read as this field; a reply always says `ad_valorem_tax`.
    ad_valorem_tax: float
    # AGEBASED: the well's age in months when the segment starts.
    age_months: NotRequired[int]
    # When an expense or tax segment starts: the library's `ExpenseModelKind` / `TaxModelKind`
    # values.
    kind: Literal["SIMPLE", "AGEBASED", "DATEBASED"]
    # Severance tax on gas revenue, a fraction.
    sev_tax_gas: float
    # Severance tax on NGL revenue, a fraction.
    sev_tax_ngl: float
    # Severance tax on oil revenue, a fraction (0.046 is 4.6%).
    sev_tax_oil: float
    # DATEBASED: `YYYY-MM-DD`, when the segment starts.
    start_date: NotRequired[str]


class TaxModel(TypedDict):
    # [{segment, field, column}] for each field of the model that is per-well: every well is charged
    # its own value from that well attribute column (a shared "own values" model, as an ARIES import
    # makes one), and the field's number in the model is only the stored fallback, no well's value.
    # segment is the index in segments (0 for shrink_yield); condensate_diff and
    # condensate_yield_bbl_mmscf, which the result does not carry, are named too; a tax rate's
    # column holds percents (4.5 is 4.5%). Empty when every field is a literal.
    field_refs: list[FieldRefInfo]
    # The model's kind. In a result that carries a model it says which shape the result is: segments
    # for price, expense, tax and diff, the two numbers for shrink_yield.
    kind: Literal["tax"]
    # The model's name.
    name: str
    # price, expense, tax and diff: the model's segments as the database holds them, each shaped as
    # the kind's set_* takes it. A shrink_yield model has none.
    segments: list[TaxSegment]


class TaxModelSetResult(TypedDict):
    """A `models set_*` result: the model as the database holds it after the write (read back, never
    echoed), in the shape `models get` answers for its kind, and whether the call started it."""

    # The call started the model; false when it replaced one.
    created: bool
    # [{segment, field, column}] for each field of the model that is per-well: every well is charged
    # its own value from that well attribute column (a shared "own values" model, as an ARIES import
    # makes one), and the field's number in the model is only the stored fallback, no well's value.
    # segment is the index in segments (0 for shrink_yield); condensate_diff and
    # condensate_yield_bbl_mmscf, which the result does not carry, are named too; a tax rate's
    # column holds percents (4.5 is 4.5%). Empty when every field is a literal.
    field_refs: list[FieldRefInfo]
    # The model's kind. In a result that carries a model it says which shape the result is: segments
    # for price, expense, tax and diff, the two numbers for shrink_yield.
    kind: Literal["tax"]
    # The model's name.
    name: str
    # price, expense, tax and diff: the model's segments as the database holds them, each shaped as
    # the kind's set_* takes it. A shrink_yield model has none.
    segments: list[TaxSegment]


class TaxSegmentInput(TypedDict):
    """One tax model segment (the library's `TaxModelSegment`): fractions."""

    # Ad valorem tax, a fraction. The misspelling `ad_valorum_tax` (the name through `upstream-edge`
    # 1.2) is read as this field; a reply always says `ad_valorem_tax`.
    ad_valorem_tax: float
    # AGEBASED: the well's age in months when the segment starts.
    age_months: NotRequired[int]
    # When an expense or tax segment starts: the library's `ExpenseModelKind` / `TaxModelKind`
    # values.
    kind: Literal["SIMPLE", "AGEBASED", "DATEBASED"]
    # Severance tax on gas revenue, a fraction.
    sev_tax_gas: float
    # Severance tax on NGL revenue, a fraction.
    sev_tax_ngl: float
    # Severance tax on oil revenue, a fraction (0.046 is 4.6%).
    sev_tax_oil: float
    # DATEBASED: `YYYY-MM-DD`, when the segment starts.
    start_date: NotRequired[str | datetime.date]


class TypeCurveApplyResult(TypedDict):
    """`type_curves apply`'s result."""

    # The call started the forecast model (new_model).
    created: bool
    # The forecast model written.
    forecast_model: str
    # Ids not in the open database.
    missing: list[str]
    # The curve written.
    name: str
    # The phases written.
    phases: list[Literal["oil", "gas", "water"]]
    # Wells a normalized curve was written onto at its base rates, for lack of a lateral length;
    # they scale once one is entered.
    unscaled: list[str]
    # The wells written (PropID strings), in the order named: each has every phase of phases.
    written: list[str]


class TypeCurveFitInfo(TypedDict):
    """How the curve was fit; null when not recorded."""

    # The forecast model the analogs' tails came from; absent when the fit read production only.
    forecasts_from: NotRequired[str]
    # `auto`: the auto-fit's own parameters; `custom`: adjusted by hand.
    kind: Literal["auto", "custom"]
    # The percentile the curve was fit to, month by month across the analogs (50 is P50).
    pxx: int


class TypeCurveFitSettings(TypedDict):
    """{b_factor_min, b_factor_max, decline_min}: the call's bounds over the production
    configuration, never the session's menu."""

    # The highest b-factor the fit tried.
    b_factor_max: float
    # The lowest b-factor the fit tried.
    b_factor_min: float
    # Effective annual, as a fraction.
    decline_min: float


class TypeCurveRow(TypedDict):
    """One type curve phase, as `type_curves get` and `run` answer it. Its Arps numbers carry a
    forecast segment's names (`forecast get`): rates are per day (bbl/d oil and water, Mcf/d gas) at
    the normalization's lateral length; declines are effective annual fractions."""

    # The API numbers of the analog wells the curve records (an analog without an API number is not
    # among them).
    analog_apis: list[str]
    # The Arps b-factor.
    b_factor: float
    # Months of the bridge segment after the build-up; 0 for none.
    bridge_months: int
    # Months of build-up before the initial rate; 0 for none.
    build_up_months: int
    # The bridge segment's effective annual decline, as a fraction. The stored number: it plays no
    # part when `bridge_months` is 0.
    decline_bridge: float
    # Initial effective annual decline, as a fraction (0.65 is 65%).
    decline_init: float
    # Terminal effective annual decline, as a fraction.
    decline_min: float
    # How the curve was fit; null when not recorded.
    fit: TypeCurveFitInfo | None
    # The curve's saved name.
    name: str
    # "none", or {"lateral_length_ft": <feet, 100 to 100,000>}: each analog's rates scaled to that
    # lateral length before the percentile is taken.
    normalization: Literal["none"] | NormalizeLateralLengthFt
    # A production phase. Written `oil`, `gas`, `water`; read in any letter case.
    phase: Literal["oil", "gas", "water"]
    # The initial rate per day: the rate on the first day after the build-up.
    rate_init: float
    # Average rate per day over the first build-up month. The stored number, as the library's
    # `type_curves()` reads it: it plays no part when `build_up_months` is 0.
    rate_start: float
    # When the phase was saved, UTC (RFC 3339); null when not recorded, and in a preview.
    saved_at: str | None
    # The login that saved the phase; null when not recorded, and in a preview.
    saved_by: str | None


class TypeCurveGetResult(TypedDict):
    """`type_curves get`'s result."""

    # {name, phase, normalization, rate_start, build_up_months, rate_init, bridge_months,
    # decline_bridge, decline_init, b_factor, decline_min, analog_apis, fit {pxx, kind: auto |
    # custom, forecasts_from?} or null, saved_by, saved_at}; rates per day at the normalization's
    # lateral length, declines effective annual fractions (a forecast segment's names).
    # normalization is "none" or {lateral_length_ft}. rate_start and decline_bridge are the stored
    # numbers and play no part when build_up_months or bridge_months is 0. analog_apis leaves out an
    # analog without an API number. saved_by and saved_at are null in a preview and where the file
    # does not record them.
    curves: list[TypeCurveRow]


class TypeCurvePhaseFit(TypedDict):
    """What `type_curves run` fit for one phase."""

    # How many analogs have a rate in the series' first month.
    first_month_analog_count: int
    # The fit's weighted miss against the series, rate and cumulative together (lower is closer);
    # compares fits of one series only.
    fit_error: float
    # Months in the percentile series the fit chased.
    month_count: int
    # A production phase. Written `oil`, `gas`, `water`; read in any letter case.
    phase: Literal["oil", "gas", "water"]


class TypeCurveRunResult(TypedDict):
    """`type_curves run`'s job result."""

    # The analog wells used (PropID strings), in the order named: the wells with a rate of a phase
    # fit.
    analogs: list[str]
    # {name, phase, normalization, rate_start, build_up_months, rate_init, bridge_months,
    # decline_bridge, decline_init, b_factor, decline_min, analog_apis, fit {pxx, kind: auto |
    # custom, forecasts_from?} or null, saved_by, saved_at}; rates per day at the normalization's
    # lateral length, declines effective annual fractions (a forecast segment's names).
    # normalization is "none" or {lateral_length_ft}. rate_start and decline_bridge are the stored
    # numbers and play no part when build_up_months or bridge_months is 0. analog_apis leaves out an
    # analog without an API number. saved_by and saved_at are null in a preview and where the file
    # does not record them.
    curves: list[TypeCurveRow]
    # As asked (YYYY-MM-DD): the production months that start before it were read. Absent when the
    # call named none.
    cutoff: NotRequired[str]
    # {phase, month_count, first_month_analog_count, fit_error} per phase fit: the months in the
    # percentile series, the analogs with a rate in its first month, the fit's weighted miss
    # (compares fits of one series only).
    fits: list[TypeCurvePhaseFit]
    # As asked; absent for history only.
    forecasts_from: NotRequired[str]
    # The curve's name.
    name: str
    # As asked: "none" or {lateral_length_ft}.
    normalization: Literal["none"] | NormalizeLateralLengthFt
    # Phases a curve of this name already had saved that the run did not fit: a save leaves them as
    # they were.
    phases_kept: list[Literal["oil", "gas", "water"]]
    # {phase, reason, message} per phase asked and not fit: reason is a code (too_few_analogs: fewer
    # than three analogs produced it; history_too_short: their history is too short to fit;
    # fit_failed: the fit found no curve), message the sentence.
    phases_skipped: list[PhaseSkipped]
    # As asked.
    pxx: int
    # On a save: wells whose forecasts already used a curve of this name and now read the new one.
    refreshed: list[str]
    # Whether a phase was written: false for a preview, and for a save that fit no phase.
    saved: bool
    # {b_factor_min, b_factor_max, decline_min}: the call's bounds over the production
    # configuration, never the session's menu.
    settings: TypeCurveFitSettings
    # {prop_id, reason, message} per well named and left out: reason is a code (not_in_database,
    # no_lateral_length, no_production), message the sentence.
    skipped: list[SkippedWell]


class WellIds(TypedDict):
    # Well ids (PropID strings), in this order.
    ids: Sequence[str]


class WellInterestRead(TypedDict):
    """One well's interests as the economics read them."""

    # The well's interest model in the scenario.
    interest_model: str
    # Net revenue interest in the effective month, percent.
    nri_pct: float
    prop_id: str
    # Only when `varies`: every segment of the schedule, by start (the rows `interest get` answers).
    segments: NotRequired[list[InterestSegment]]
    # The schedule has more than one distinct WI / NRI pair over the well's life.
    varies: bool
    # Working interest in the effective month, percent (100.0 = 100%).
    wi_pct: float


class WellInterestsResult(TypedDict):
    """`wells interests`' result."""

    # The ribbon's effective date the values are read in, YYYY-MM (as economics names it).
    effective_date: str
    # Ids not in the open database.
    missing: list[str]
    # The scenario read.
    scenario: str
    # Wells with no models in the scenario.
    unassigned: list[str]
    # {prop_id, interest_model, wi_pct, nri_pct, varies, segments?} per well found, in the order
    # named: the well's interest model in the scenario at the effective date, in percent (75.0 is
    # 75%); a well with no interest rows reads 0, as the economics do. varies is true when the
    # schedule has more than one distinct WI / NRI pair; segments ([{start, wi_pct, nri_pct}],
    # interest get's rows) lists every one then.
    wells: list[WellInterestRead]


class WellListResult(TypedDict):
    """`wells list`'s result: rows aligned with `fields` (the tabular rule)."""

    # How many wells the pick holds: the rows answered, or written to path.
    count: int
    # What each column's cells hold, one per field in the fields' order: string, number, boolean,
    # date (a string, YYYY-MM-DD), month (a string, YYYY-MM) or datetime (a string, RFC 3339). Any
    # cell may be null. A CSV file written for a path (where the call takes one) carries no types:
    # each cell there is the text of the inline cell (a number as JSON writes it, true or false, an
    # empty field for null), so read the file's columns by these types, and keep a string column
    # text (a prop_id or an api made of digits is not a number).
    field_types: list[Literal["string", "number", "boolean", "date", "month", "datetime", "unknown"]]
    # The column names: prop_id, name, api, then the columns asked, in the order asked (one already
    # among the first three is not repeated).
    fields: list[str]
    # Ids asked for that are not in the open database; empty for a set.
    missing: list[str]
    # The CSV file written, when the call named one.
    path: NotRequired[str]
    # One row per well, each an array of cells aligned with fields, in the well table's order; name
    # (lease and well number) and api are null when the well has none. Names are the database's text
    # verbatim (spacing included): match on prop_id, use name as a label. Absent when the rows were
    # written to path.
    rows: NotRequired[list[list[Any]]]


class WellModelsRow(TypedDict):
    """One well's model names in a scenario."""

    capex_model: str
    diff_model: str
    expense_model: str
    interest_model: str
    prop_id: str
    shrink_yield_model: str
    tax_model: str


class WellModelsResult(TypedDict):
    """`well_models`' result."""

    # Ids not in the open database.
    missing: list[str]
    # The scenario.
    scenario: str
    # Wells with no assignments in the scenario; nothing is written for them.
    unassigned: list[str]
    # {prop_id, expense_model, capex_model, diff_model, tax_model, shrink_yield_model,
    # interest_model} per well after the call, in the order named.
    wells: list[WellModelsRow]


class WellPickIds(TypedDict):
    # Well ids (PropID strings), in this order.
    ids: Sequence[str]


class WellPickSet(TypedDict):
    # A set of the main window's well table.
    set: Literal["all", "shown", "selected"]


class WellProductionResult(TypedDict):
    """`wells production`' result: rows aligned with `fields` (the tabular rule)."""

    # Rows answered, or written to path.
    count: int
    # What each column's cells hold, one per field in the fields' order: string, number, boolean,
    # date (a string, YYYY-MM-DD), month (a string, YYYY-MM) or datetime (a string, RFC 3339). Any
    # cell may be null. A CSV file written for a path (where the call takes one) carries no types:
    # each cell there is the text of the inline cell (a number as JSON writes it, true or false, an
    # empty field for null), so read the file's columns by these types, and keep a string column
    # text (a prop_id or an api made of digits is not a number).
    field_types: list[Literal["string", "number", "boolean", "date", "month", "datetime", "unknown"]]
    # The column names: prop_id, month (YYYY-MM), gross_oil_bbl, gross_gas_mcf, gross_water_bbl
    # (forecast volumes' and economics run_cashflow's names for the same volumes).
    fields: list[str]
    # The first month, YYYY-MM.
    from_month: str
    # Ids not in the open database.
    missing: list[str]
    # The CSV file written, when the call named one.
    path: NotRequired[str]
    # One row per well and month with a stored row, each an array of cells aligned with fields:
    # wells in the order named and months ascending, gross volumes as stored (null where the row has
    # none); a month without a row is absent, never zero. Absent when written to path.
    rows: NotRequired[list[list[Any]]]
    # The last month, YYYY-MM.
    to_month: str


class WellsDeleteResult(TypedDict):
    """`wells delete`'s result."""

    # The wells deleted, in the order first named, each once.
    deleted: list[str]
    # Ids not in the open database (nothing to delete).
    missing: list[str]


class WellsFilterResult(TypedDict):
    """The result of `wells add_filter`, `remove_filter` and `clear_filters`: the chips the table
    has after the call and what they show."""

    # The well table's filter chips after the call, in their order: {id, column, op, label} each, as
    # selection answers them.
    filters: list[FilterInfo]
    # add_filter: the new chip's id, for remove_filter.
    id: NotRequired[int]
    # How many wells the table shows under them.
    shown_count: int


class WellsResult(TypedDict):
    """`wells`'s result."""

    # show_only, select: Ids not in the open database.
    missing: list[str]
    # Wells of the set the table shows after the call.
    shown_count: int


class WindowResult(TypedDict):
    """`window`'s result."""

    # false for open on a window already open (it was raised) and for close on one that was not.
    changed: bool
    # Whether the window is open (or about to show) after the call.
    open: bool
    # The window named.
    window: Literal["forecast_insights", "spatial_forecasting"]
