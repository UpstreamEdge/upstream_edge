"""Writers save what Obsidian itself saves, and reject values Obsidian would
misread.

Each rule was found by saving the same input in Obsidian and through this
library, then comparing the rows in the file.
"""

from __future__ import annotations

import dataclasses
import math
import sqlite3
import struct
from datetime import date, datetime
from pathlib import Path

import pytest
from conftest import (
    change_log,
    create_bookkeeping_schema,
    create_field_refs_schema,
    create_scenario_schema,
    exec_sql,
    field_refs,
    seed_models,
)

from upstream_edge.obsidian_db import (
    CapexItem,
    CapexJobType,
    Database,
    DiffModelSegment,
    DiffType,
    ExpenseModelKind,
    ExpenseModelSegment,
    ForecastKind,
    ForecastSegment,
    InterestSegment,
    ModelFieldRefWarning,
    Phase,
    PriceModelSegment,
    RsvCat,
    TaxModelKind,
    TaxModelSegment,
    ValidationError,
)
from upstream_edge.obsidian_db.writers import _stored, _stored_decline, _stored_tax_rate


def make(tmp_path):
    path = tmp_path / "stored.obsdb"
    create_scenario_schema(path)
    seed_models(path)
    create_bookkeeping_schema(path)
    create_field_refs_schema(path)
    with Database.open(path, change_log=False) as db:
        for prop_id in ("P1", "P2", "P3"):
            db.add_well(prop_id, rsv_cat=RsvCat.PDP)
    return path


def rows(path, sql, *args):
    conn = sqlite3.connect(path)
    try:
        return conn.execute(sql, args).fetchall()
    finally:
        conn.close()


def as_stored(value: float) -> float:
    return struct.unpack("<f", struct.pack("<f", value))[0]


# ── the rounding ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("value", "decimals", "stored"),
    [
        (412.5678, 2, 412.57),
        (1.234567, 2, 1.23),
        (0.654321, 4, 0.6543),
        (0.0612345, 4, 0.0612),
        (71.123456789, 5, 71.12346),
        (9123.456789, 2, 9123.46),
        (0.125, 2, 0.13),  # halves round away from zero
        (-0.125, 2, -0.13),
        (2.5, 0, 3.0),
        (-2.5, 0, -3.0),
        (-0.0001, 2, 0.0),  # never negative zero
        (0.0, 4, 0.0),
        (70.0, 5, 70.0),
    ],
)
def test_numbers_round_half_away_from_zero(value, decimals, stored):
    assert _stored(value, decimals) == stored
    assert str(_stored(value, decimals)) != "-0.0"


def test_rounding_uses_the_value_obsidian_holds():
    """Rounding uses the value Obsidian holds. As Obsidian holds it, 8.345 is
    slightly above the half and rounds up; 1.005 is slightly below it and
    rounds down."""
    assert as_stored(8.345) > 8.345
    assert _stored(8.345, 2) == 8.35
    assert as_stored(1.005) < 1.005
    assert _stored(1.005, 2) == 1.0


def test_decline_that_rounds_to_one_is_capped_below_one():
    assert _stored_decline(0.99996) == 0.9999
    assert _stored_decline(0.99994) == 0.9999
    assert _stored_decline(-0.4) == -0.4


TOO_LARGE = [1e39, -1e39, 10**40, 10**400]


@pytest.mark.parametrize("value", TOO_LARGE)
def test_number_too_large_is_rejected_by_every_writer(tmp_path, value):
    """A number larger than Obsidian can store is refused by every writer."""
    path = make(tmp_path)
    day = date(2026, 1, 1)
    writes = [
        lambda db: db.set_price_model("BIG", [PriceModelSegment(day, value, 3.0, 20.0)]),
        lambda db: db.set_expense_model("BIG", [expense(fixed=value)]),
        lambda db: db.set_diff_model("BIG", [diff(day, value)]),
        lambda db: db.set_shrink_yield_model("BIG", gas_shrink_frac=0.1, ngl_yield_bbl_mmscf=value),
        lambda db: db.set_forecast("P1", "MAIN", Phase.OIL, [segment(rate_init=abs(value))]),
        lambda db: db.set_capex("P1", "MAIN", [CapexItem(day, CapexJobType.DRILLING, value)]),
        lambda db: db.set_abandonment("P1", "MAIN", value),
    ]
    before = Path(path).read_bytes()
    with Database.open(path) as db:
        for write in writes:
            with pytest.raises(ValidationError):
                write(db)
    assert Path(path).read_bytes() == before


# ── forecasts ────────────────────────────────────────────────────────────────


def segment(**changes) -> ForecastSegment:
    values = {
        "start": date(2027, 1, 1),
        "rate_init": 400.0,
        "decline_init": 0.7,
        "b_factor": 1.1,
        "decline_min": 0.06,
    }
    return ForecastSegment(**{**values, **changes})


def test_forecast_segment_is_rounded_to_obsidians_precision(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_forecast(
            "P1",
            "MAIN",
            Phase.OIL,
            [
                segment(
                    rate_init=412.5678,
                    decline_init=0.654321,
                    b_factor=1.234567,
                    decline_min=0.0612345,
                )
            ],
        )
        back = db.forecasts("P1", "MAIN")[0]
    assert rows(
        path,
        "select rate_init, decline_init, b_factor, decline_min from Forecast where prop_id = 'P1'",
    ) == [(412.57, 0.6543, 1.23, 0.0612)]
    assert (back.rate_init, back.decline_init, back.b_factor, back.decline_min) == (
        412.57,
        0.6543,
        1.23,
        0.0612,
    )


def test_forecast_segment_already_rounded_is_saved_unchanged(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_forecast("P1", "MAIN", Phase.OIL, [segment(start=date(2027, 1, 19))])
    assert rows(
        path,
        "select start, rate_init, decline_init, b_factor, decline_min from Forecast where prop_id = 'P1'",
    ) == [
        ("2027-01-19", 400.0, 0.7, 1.1, 0.06)  # forecast segments keep their exact day
    ]


@pytest.mark.parametrize(
    ("changes", "says"),
    [
        ({"b_factor": 7.5}, "0 to 5"),
        ({"b_factor": 5.01}, "0 to 5"),
        ({"b_factor": -0.5}, "0 to 5"),
        ({"decline_init": 1.0}, "below 1"),
        ({"decline_min": 1.2}, "below 1"),
        ({"rate_init": -10.0}, "0 or more"),
        ({"rate_init": 10_000_000.5}, "at most 10,000,000 a day"),
        ({"rate_init": 3e38}, "at most 10,000,000 a day"),
        ({"decline_init": -0.4, "decline_min": 0.06}, "incline"),
        ({"decline_init": -0.4, "decline_min": -0.4, "b_factor": 1.1}, "incline"),
        ({"decline_init": 0.5, "decline_min": -0.1}, "incline"),
    ],
)
def test_forecast_values_obsidian_would_misread_are_rejected(tmp_path, changes, says):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_forecast("P1", "MAIN", Phase.OIL, [segment()])
        with pytest.raises(ValidationError, match=says):
            db.set_forecast("P1", "MAIN", Phase.OIL, [segment(**changes)])
        assert [f.rate_init for f in db.forecasts("P1", "MAIN")] == [400.0], "nothing was replaced"


@pytest.mark.parametrize(
    "changes",
    [
        {"b_factor": 0.0},
        {"b_factor": 5.0},
        {"rate_init": 0.0},
        {"rate_init": 10_000_000.0},
        {"decline_init": 0.05, "decline_min": 0.2},  # a terminal decline above the initial one
        {"decline_init": 0.9999},
    ],
)
def test_forecast_boundary_values_are_accepted(tmp_path, changes):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_forecast("P1", "MAIN", Phase.OIL, [segment(**changes)])
        assert len(db.forecasts("P1", "MAIN")) == 1


@pytest.mark.parametrize("numbers", [(0.0, 0.0, 0.0, 0.0), (350.0, 1.5, 9.0, -2.0)])
def test_type_curve_segment_saves_only_the_curve_name(tmp_path, numbers):
    # Obsidian saves only the curve name when a type curve is applied. The
    # numbers are ignored, so a decline segment's limits do not apply to them.
    path = make(tmp_path)
    curve = ForecastSegment(date(2027, 1, 1), *numbers, type_curve="WC-A")
    with Database.open(path) as db:
        db.set_forecast("P1", "MAIN", Phase.OIL, [curve])
        (row,) = db.forecasts("P1", "MAIN")
        assert (row.kind, row.type_curve, row.rate_init) == (ForecastKind.TYPE_CURVE, "WC-A", None)
    assert rows(
        path,
        "SELECT type_curve, rate_init, decline_init, b_factor, decline_min FROM Forecast",
    ) == [("WC-A", None, None, None, None)]


# ── prices ───────────────────────────────────────────────────────────────────


def test_price_is_saved_on_the_first_of_the_month_to_five_decimals(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_price_model(
            "DECK",
            [
                PriceModelSegment(date(2028, 7, 31), 66.1, 3.6, 21.37),
                PriceModelSegment(date(2026, 1, 17), 71.123456789, 3.333333333, 0.1 + 0.2),
            ],
        )
        back = db.price_models("DECK")
    assert rows(
        path,
        "select start_date, oil, gas, ngl from PriceModel where price_model_name = 'DECK' order by 1",
    ) == [
        ("2026-01-01", 71.12346, 3.33333, 0.3),
        ("2028-07-01", 66.1, 3.6, 21.37),
    ]
    assert [p.start_date for p in back] == [date(2026, 1, 1), date(2028, 7, 1)]


@pytest.mark.parametrize("second", [date(2026, 1, 1), date(2026, 1, 20), date(2026, 1, 31)])
def test_two_price_segments_in_one_month_are_rejected(tmp_path, second):
    path = make(tmp_path)
    deck = [
        PriceModelSegment(date(2026, 1, 1), 70.0, 3.0, 20.0),
        PriceModelSegment(second, 60.0, 3.0, 20.0),
    ]
    with (
        Database.open(path) as db,
        pytest.raises(ValidationError, match="two segments start in 2026-01"),
    ):
        db.set_price_model("DECK", deck)
    assert rows(path, "select count(*) from PriceModel where price_model_name = 'DECK'") == [(0,)]


def test_negative_price_is_accepted(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_price_model("NEG", [PriceModelSegment(date(2026, 1, 1), -5.0, 3.0, 20.0)])
        assert db.price_models("NEG")[0].oil == -5.0


# ── differentials ────────────────────────────────────────────────────────────


def diff(day: date, oil: float = -2.0) -> DiffModelSegment:
    return DiffModelSegment(
        day, DiffType.DOLLAR, oil, DiffType.FRACTION, 0.9, DiffType.FRACTION, 0.3
    )


def test_differential_is_saved_on_the_first_of_the_month_to_four_decimals(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_diff_model("BASIS", [diff(date(2026, 4, 9), -2.123456)])
    assert rows(
        path,
        "select start_date, oil_diff, gas_diff, ngl_diff from DiffModel where diff_model_name = 'BASIS'",
    ) == [("2026-04-01", -2.1235, 0.9, 0.3)]


CONDENSATE = "select start_date, condensate_diff_method, condensate_diff from DiffModel where diff_model_name = 'BASIS' order by 1"


def condensate_rows(path, *held):
    """Give the BASIS model rows that carry their own condensate differential."""
    exec_sql(
        path,
        [
            (
                "insert into DiffModel values ('BASIS', ?, 'DOLLAR', -1.0, 'FRACTION', 0.9, 'FRACTION', 0.3, ?, ?)",
                row,
            )
            for row in held
        ],
    )


def test_new_differential_month_keeps_the_condensate_in_effect(tmp_path):
    """The library does not expose condensate, so a write must never change
    it: a new month takes what was in effect that month, as adding a row in
    Obsidian's editor does."""
    path = make(tmp_path)
    # A mid-month row from an older Obsidian version, and a later one.
    condensate_rows(path, ("2026-04-09", "DOLLAR", -4.5), ("2028-01-01", "DOLLAR", -6.0))
    months = [
        date(2025, 1, 1),
        date(2026, 4, 1),
        date(2027, 1, 1),
        date(2028, 1, 1),
        date(2030, 1, 1),
    ]
    with Database.open(path) as db:
        db.set_diff_model("BASIS", [diff(month) for month in months])
    assert rows(path, CONDENSATE) == [
        ("2025-01-01", "DOLLAR", -4.5),  # before every row: the earliest row's
        ("2026-04-01", "DOLLAR", -4.5),  # its own month's
        ("2027-01-01", "DOLLAR", -4.5),  # the latest earlier row's
        ("2028-01-01", "DOLLAR", -6.0),  # its own month's
        ("2030-01-01", "DOLLAR", -6.0),  # the latest earlier row's
    ]


def test_moving_a_differential_segment_keeps_its_condensate(tmp_path):
    path = make(tmp_path)
    condensate_rows(path, ("2026-01-01", "FRACTION", 0.85))
    with Database.open(path) as db:
        db.set_diff_model("BASIS", [diff(date(2026, 2, 1))])
    assert rows(path, CONDENSATE) == [("2026-02-01", "FRACTION", 0.85)]


def test_new_differential_model_gets_the_default_condensate(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_diff_model("BASIS", [diff(date(2026, 1, 1)), diff(date(2027, 1, 1))])
    # A fraction of 1.0: condensate sells at the oil price.
    assert rows(path, CONDENSATE) == [
        ("2026-01-01", "FRACTION", 1.0),
        ("2027-01-01", "FRACTION", 1.0),
    ]


# ── expense models ───────────────────────────────────────────────────────────


def expense(kind=ExpenseModelKind.SIMPLE, fixed=9000.0, **start) -> ExpenseModelSegment:
    return ExpenseModelSegment(kind, fixed, 1.0, 0.1, 0.5, **start)


AGED, DATED, SIMPLE = (
    ExpenseModelKind.AGE_BASED,
    ExpenseModelKind.DATE_BASED,
    ExpenseModelKind.SIMPLE,
)


@pytest.mark.parametrize(
    ("segments", "stored"),
    [
        # A single-segment model is SIMPLE, whatever its start.
        ([expense()], [("SIMPLE", 9000.0)]),
        ([expense(DATED, start_date=date(2026, 5, 20))], [("SIMPLE", 9000.0)]),
        ([expense(AGED, age_months=0)], [("SIMPLE", 9000.0)]),
        # An age-based model gets a month-0 copy of its first segment.
        ([expense(AGED, age_months=12)], [("AGEBASED(0)", 9000.0), ("AGEBASED(12)", 9000.0)]),
        (
            [expense(AGED, 7000.0, age_months=24), expense(AGED, age_months=12)],
            [("AGEBASED(0)", 9000.0), ("AGEBASED(12)", 9000.0), ("AGEBASED(24)", 7000.0)],
        ),
        (
            [expense(AGED, age_months=0), expense(AGED, 7000.0, age_months=24)],
            [("AGEBASED(0)", 9000.0), ("AGEBASED(24)", 7000.0)],
        ),
        # In a model with several segments, a SIMPLE one is dated 2000-01-01.
        (
            [expense(), expense(DATED, 7000.0, start_date=date(2030, 1, 1))],
            [("DATEBASED(2000-01-01)", 9000.0), ("DATEBASED(2030-01-01)", 7000.0)],
        ),
        # A dated segment comes first, so no month-0 copy is added.
        (
            [expense(), expense(AGED, 7000.0, age_months=24)],
            [("DATEBASED(2000-01-01)", 9000.0), ("AGEBASED(24)", 7000.0)],
        ),
        (
            [expense(AGED, age_months=6), expense(DATED, 7000.0, start_date=date(2030, 1, 1))],
            [("DATEBASED(2030-01-01)", 7000.0), ("AGEBASED(6)", 9000.0)],
        ),
        # A dated segment keeps its day.
        (
            [
                expense(DATED, start_date=date(2026, 5, 20)),
                expense(DATED, 7000.0, start_date=date(2030, 1, 1)),
            ],
            [("DATEBASED(2026-05-20)", 9000.0), ("DATEBASED(2030-01-01)", 7000.0)],
        ),
    ],
)
def test_expense_model_is_saved_the_way_obsidian_saves_it(tmp_path, segments, stored):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_expense_model("LOE", segments)
        assert len(db.expense_models("LOE")) == len(stored)
    assert (
        rows(
            path,
            "select model_type, fixed_monthly from ExpenseModel where exp_model_name = 'LOE' order by rowid",
        )
        == stored
    )


def test_expense_numbers_are_rounded_to_two_and_four_decimals(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_expense_model(
            "LOE", [ExpenseModelSegment(SIMPLE, 9123.456789, 1.23456789, 0.123456, 0.55556)]
        )
    assert rows(
        path,
        "select fixed_monthly, variable_oil, variable_gas, variable_water from ExpenseModel where exp_model_name = 'LOE'",
    ) == [(9123.46, 1.2346, 0.1235, 0.5556)]


def test_simple_segment_next_to_one_dated_2000_is_rejected(tmp_path):
    path = make(tmp_path)
    clash = [expense(), expense(DATED, start_date=date(2000, 1, 1))]
    with Database.open(path) as db, pytest.raises(ValidationError, match="start together"):
        db.set_expense_model("LOE", clash)
    with Database.open(path) as db, pytest.raises(ValidationError, match="start together"):
        db.set_tax_model("SEV", [tax(), tax(DATED_TAX, start_date=date(2000, 1, 1))])
    assert rows(path, "select count(*) from ExpenseModel where exp_model_name = 'LOE'") == [(0,)]


def test_field_references_follow_the_saved_segments(tmp_path):
    """The model has segments at months 0 and 12, each with a field reference.
    Writing it again with only the month-12 segment adds the month-0 copy, so
    there are still two segments and both references stay in place."""
    path = make(tmp_path)
    with Database.open(path, change_log=False) as db:
        db.set_expense_model(
            "LOE", [expense(AGED, age_months=0), expense(AGED, 7000.0, age_months=12)]
        )
    for key, column in (("AGEBASED(0)", "A"), ("AGEBASED(12)", "B")):
        exec_sql(
            path,
            [
                (
                    "insert into EconModelFieldRefs values ('Expense', 'LOE', ?, 'fixed_monthly', ?)",
                    (key, column),
                )
            ],
        )
    before = field_refs(path)
    with Database.open(path) as db, pytest.warns(ModelFieldRefWarning, match="per well"):
        db.set_expense_model("LOE", [expense(AGED, 8000.0, age_months=12)])
    assert field_refs(path) == before
    assert rows(
        path,
        "select model_type, fixed_monthly from ExpenseModel where exp_model_name = 'LOE' order by rowid",
    ) == [
        ("AGEBASED(0)", 8000.0),
        ("AGEBASED(12)", 8000.0),
    ]


# ── tax models ───────────────────────────────────────────────────────────────

DATED_TAX, AGED_TAX = TaxModelKind.DATE_BASED, TaxModelKind.AGE_BASED


def tax(kind=TaxModelKind.SIMPLE, **changes) -> TaxModelSegment:
    values = {
        "sev_tax_oil": 0.046,
        "sev_tax_gas": 0.075,
        "sev_tax_ngl": 0.07,
        "ad_valorem_tax": 0.02,
    }
    start = {key: changes.pop(key) for key in ("age_months", "start_date") if key in changes}
    return TaxModelSegment(kind, **{**values, **changes}, **start)


@pytest.mark.parametrize("field", ["sev_tax_oil", "sev_tax_gas", "sev_tax_ngl", "ad_valorem_tax"])
@pytest.mark.parametrize("rate", [0.5001, 0.55, 1.0, 1.2, -0.01, float("nan")])
def test_tax_rate_outside_0_to_one_half_is_rejected(tmp_path, field, rate):
    path = make(tmp_path)
    with Database.open(path) as db, pytest.raises(ValidationError, match="between 0 and 0.5"):
        db.set_tax_model("SEV", [tax(**{field: rate})])
    assert rows(path, "select count(*) from TaxModel where tax_model_name = 'SEV'") == [(0,)]


def test_tax_rate_of_one_half_is_accepted_and_rates_round_to_four_decimals(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_tax_model("SEV", [tax(sev_tax_oil=0.5, sev_tax_gas=0.0461234, ad_valorem_tax=0.0)])
    assert rows(
        path,
        "select sev_tax_oil, sev_tax_gas, sev_tax_ngl from TaxModel where tax_model_name = 'SEV'",
    ) == [(0.5, 0.0461, 0.07)]


@pytest.mark.parametrize(
    ("segments", "stored"),
    [
        ([tax(DATED_TAX, start_date=date(2026, 3, 17))], ["SIMPLE"]),
        ([tax(AGED_TAX, age_months=12)], ["SIMPLE"]),  # tax models get no month-0 copy
        (
            [tax(AGED_TAX, age_months=12), tax(AGED_TAX, age_months=36)],
            ["AGEBASED(12)", "AGEBASED(36)"],
        ),
        (
            [tax(), tax(DATED_TAX, start_date=date(2030, 1, 1))],
            ["DATEBASED(2000-01-01)", "DATEBASED(2030-01-01)"],
        ),
        (
            [
                tax(DATED_TAX, start_date=date(2030, 1, 1)),
                tax(DATED_TAX, start_date=date(2026, 3, 17)),
            ],
            ["DATEBASED(2026-03-17)", "DATEBASED(2030-01-01)"],
        ),
    ],
)
def test_tax_model_is_saved_the_way_obsidian_saves_it(tmp_path, segments, stored):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_tax_model("SEV", segments)
    assert [
        row[0]
        for row in rows(
            path, "select model_type from TaxModel where tax_model_name = 'SEV' order by rowid"
        )
    ] == stored


# ── shrink and yield ─────────────────────────────────────────────────────────


def test_negative_ngl_yield_is_rejected_and_shrink_yield_values_are_rounded(
    tmp_path,
):
    path = make(tmp_path)
    with Database.open(path) as db:
        for bad in (-3.0, float("nan"), float("inf")):
            with pytest.raises(ValidationError, match="ngl_yield_bbl_mmscf"):
                db.set_shrink_yield_model("PLANT", gas_shrink_frac=0.9, ngl_yield_bbl_mmscf=bad)
        db.set_shrink_yield_model("PLANT", gas_shrink_frac=0.876543, ngl_yield_bbl_mmscf=61.3456789)
    assert rows(
        path,
        "select gas_shrink_frac, ngl_yield_bbl_mmscf from ShrinkYieldModel where shrink_yield_model_name = 'PLANT'",
    ) == [(0.8765, 61.34568)]


# ── capex ────────────────────────────────────────────────────────────────────


def test_capex_cost_is_saved_to_the_cent(tmp_path):
    path = make(tmp_path)
    items = [
        CapexItem(date(2027, 1, 1), CapexJobType.DRILLING, 1234.56),
        CapexItem(date(2027, 2, 1), CapexJobType.COMPLETIONS, 99.999),
        CapexItem(date(2027, 3, 1), CapexJobType.FACILITIES, 0.125),
        CapexItem(date(2027, 4, 1), CapexJobType.OTHER, 4_100_000.5),
    ]
    with Database.open(path) as db:
        db.set_capex("P1", "MAIN", items)
    assert rows(
        path, "select cost_gross from Capex where prop_id = 'P1' and model = 'MAIN' order by date"
    ) == [(1234.56,), (100.0,), (0.13,), (4_100_000.5,)]


def test_a_capex_cost_in_the_millions_keeps_what_obsidian_holds(tmp_path):
    """A large cost is saved to about seven significant digits, as Obsidian
    saves it, so the library and the app leave the same number in the file."""
    path = make(tmp_path)
    items = [
        CapexItem(date(2027, 1, 1), CapexJobType.DRILLING, 250_000.55),
        CapexItem(date(2027, 2, 1), CapexJobType.DRILLING, 3_200_000.17),
        CapexItem(date(2027, 3, 1), CapexJobType.DRILLING, 8_123_456.78),
    ]
    with Database.open(path) as db:
        db.set_capex("P1", "MAIN", items)
        read = [line.cost_gross for line in db.capex(model="MAIN") if line.prop_id == "P1"]
    held = [250_000.55, 3_200_000.25, 8_123_457.0]
    assert read == held
    assert rows(
        path, "select cost_gross from Capex where prop_id = 'P1' and model = 'MAIN' order by date"
    ) == [(cost,) for cost in held]


# ── interests ────────────────────────────────────────────────────────────────


def test_interest_is_saved_on_the_first_of_the_month_one_segment_per_month(tmp_path):
    path = make(tmp_path)
    schedule = [
        InterestSegment(date(2000, 1, 1), 100.0, 80.0),
        InterestSegment(date(2030, 6, 18), 50.0, 40.0),
    ]
    with Database.open(path) as db:
        db.set_interest("P1", "MAIN", schedule)
        with pytest.raises(ValidationError, match="two segments start in 2030-06"):
            db.set_interest(
                "P1", "MAIN", [*schedule, InterestSegment(date(2030, 6, 1), 25.0, 20.0)]
            )
    assert rows(
        path,
        "select start, wi_pct, nri_pct from Interest where prop_id = 'P1' and model = 'MAIN' order by 1",
    ) == [
        ("2000-01-01", 100.0, 80.0),
        ("2030-06-01", 50.0, 40.0),
    ]


def test_new_interest_model_logs_only_the_wells_named(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_interest(["P1", "P2"], "FARMOUT", [InterestSegment(date(2000, 1, 1), 50.0, 40.0)])
    assert rows(
        path, "select prop_id, wi_pct from Interest where model = 'FARMOUT' order by 1"
    ) == [("P1", 50.0), ("P2", 50.0), ("P3", 0.0)]
    assert [(table, prop_id, detail) for table, prop_id, detail, _, _ in change_log(path)] == [
        ("Interest", "P1", "FARMOUT"),
        ("Interest", "P2", "FARMOUT"),
    ]


# ── names ────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("name", ["", " ", "   ", "\t"])
def test_blank_model_name_is_rejected_by_every_writer(tmp_path, name):
    path = make(tmp_path)
    writes = [
        lambda db: db.set_price_model(name, [PriceModelSegment(date(2026, 1, 1), 70.0, 3.0, 20.0)]),
        lambda db: db.set_expense_model(name, [expense()]),
        lambda db: db.set_tax_model(name, [tax()]),
        lambda db: db.set_diff_model(name, [diff(date(2026, 1, 1))]),
        lambda db: db.set_shrink_yield_model(name, gas_shrink_frac=0.9, ngl_yield_bbl_mmscf=10.0),
        lambda db: db.set_interest("P1", name, [InterestSegment(date(2000, 1, 1), 100.0, 80.0)]),
    ]
    before = {
        table: rows(path, f"select count(*) from {table}")
        for table in (
            "PriceModel",
            "ExpenseModel",
            "TaxModel",
            "DiffModel",
            "ShrinkYieldModel",
            "Interest",
        )
    }
    with Database.open(path) as db:
        for write in writes:
            with pytest.raises(ValidationError, match="non-empty"):
                write(db)
    assert {table: rows(path, f"select count(*) from {table}") for table in before} == before


def test_name_with_trailing_space_is_accepted_and_stored_without_it(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_price_model("DECK ", [PriceModelSegment(date(2026, 1, 1), 70.0, 3.0, 20.0)])
        assert [p.name for p in db.price_models("DECK ")] == ["DECK"]


# ── input types ──────────────────────────────────────────────────────────────


def test_datetime_starts_are_saved_as_plain_dates(tmp_path):
    """A datetime (or a pandas Timestamp) must not put a time of day in the
    segment's text: Obsidian cannot read such a segment and falls back to the
    model's first segment for the well's whole life."""
    path = make(tmp_path)
    first, second = datetime(2026, 1, 1, 8, 30), datetime(2027, 1, 1)
    with Database.open(path) as db:
        db.set_expense_model(
            "LOE",
            [expense(DATED, start_date=first), expense(DATED, 7000.0, start_date=second)],
        )
        db.set_tax_model(
            "SEV", [tax(DATED_TAX, start_date=first), tax(DATED_TAX, start_date=second)]
        )
    stored = [("DATEBASED(2026-01-01)",), ("DATEBASED(2027-01-01)",)]
    assert rows(path, "select model_type from ExpenseModel where exp_model_name = 'LOE'") == stored
    assert rows(path, "select model_type from TaxModel where tax_model_name = 'SEV'") == stored


def test_field_references_survive_datetime_starts(tmp_path):
    path = make(tmp_path)
    with Database.open(path, change_log=False) as db:
        db.set_expense_model(
            "LOE",
            [
                expense(DATED, start_date=date(2026, 1, 1)),
                expense(DATED, 7000.0, start_date=date(2027, 1, 1)),
            ],
        )
        db.set_diff_model("BASIS", [diff(date(2026, 1, 1)), diff(date(2027, 1, 1))])
    exec_sql(
        path,
        [
            "insert into EconModelFieldRefs values ('Expense', 'LOE', 'DATEBASED(2027-01-01)', 'fixed_monthly', 'A')",
            "insert into EconModelFieldRefs values ('Diff', 'BASIS', 'DATEBASED(2027-01-01)', 'oil_diff', 'B')",
        ],
    )
    with Database.open(path) as db, pytest.warns(ModelFieldRefWarning, match="per well"):
        db.set_expense_model(
            "LOE",
            [
                expense(DATED, start_date=datetime(2026, 2, 1)),
                expense(DATED, 7000.0, start_date=datetime(2027, 2, 1, 12)),
            ],
        )
        db.set_diff_model("BASIS", [diff(datetime(2026, 2, 1)), diff(datetime(2027, 2, 14, 9))])
        assert len(db.model_field_refs()) == 2
    assert [(row[1], row[2]) for row in field_refs(path)] == [
        ("BASIS", "DATEBASED(2027-02-01)"),
        ("LOE", "DATEBASED(2027-02-01)"),
    ]


def test_a_list_may_mix_dates_and_datetimes(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_price_model(
            "DECK",
            [
                PriceModelSegment(datetime(2027, 1, 1), 65.0, 3.0, 20.0),
                PriceModelSegment(date(2026, 1, 1), 70.0, 3.0, 20.0),
            ],
        )
        db.set_diff_model("BASIS", [diff(datetime(2027, 1, 1)), diff(date(2026, 1, 1))])
        db.set_interest(
            "P1",
            "MAIN",
            [
                InterestSegment(datetime(2027, 1, 1), 50.0, 40.0),
                InterestSegment(date(2026, 1, 1), 100.0, 80.0),
            ],
        )
        db.set_forecast(
            "P1",
            "MAIN",
            Phase.OIL,
            [segment(start=datetime(2028, 1, 1)), segment(start=date(2027, 1, 1))],
        )
        assert [p.start_date for p in db.price_models("DECK")] == [
            date(2026, 1, 1),
            date(2027, 1, 1),
        ]
        assert [f.start for f in db.forecasts("P1", "MAIN")] == [date(2027, 1, 1), date(2028, 1, 1)]


def test_a_text_date_is_rejected_with_a_validation_error(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        with pytest.raises(ValidationError, match="a date is required"):
            db.set_price_model("DECK", [PriceModelSegment("2026-01-01", 70.0, 3.0, 20.0)])  # type: ignore[arg-type]
        with pytest.raises(ValidationError, match="a date is required"):
            db.set_interest("P1", "MAIN", [InterestSegment("2026-01-01", 100.0, 80.0)])  # type: ignore[arg-type]
        with pytest.raises(ValidationError, match="must be a date"):
            db.set_forecast("P1", "MAIN", Phase.OIL, [segment(start="2027-01-01")])


@pytest.mark.parametrize("age", [6.0, -1, 65536, True, "12", 1.5])
def test_age_months_must_be_a_whole_number_obsidian_can_hold(tmp_path, age):
    path = make(tmp_path)
    with Database.open(path) as db:
        with pytest.raises(ValidationError, match="age_months must be a whole number"):
            db.set_expense_model(
                "LOE", [expense(AGED, age_months=0), expense(AGED, age_months=age)]
            )
        with pytest.raises(ValidationError, match="age_months must be a whole number"):
            db.set_tax_model("SEV", [tax(AGED_TAX, age_months=0), tax(AGED_TAX, age_months=age)])
    assert rows(path, "select count(*) from ExpenseModel where exp_model_name = 'LOE'") == [(0,)]


def test_the_largest_age_is_accepted(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_tax_model("SEV", [tax(AGED_TAX, age_months=0), tax(AGED_TAX, age_months=65535)])
        assert [t.age_months for t in db.tax_models("SEV")] == [0, 65535]


def test_a_number_of_another_type_is_rejected_and_the_message_names_the_type(tmp_path):
    numpy = pytest.importorskip("numpy")
    path = make(tmp_path)
    with Database.open(path) as db:
        with pytest.raises(ValidationError, match=r"numpy\.int64; pass a Python int or float"):
            db.set_price_model(
                "DECK", [PriceModelSegment(date(2026, 1, 1), numpy.int64(70), 3.0, 20.0)]
            )
        # numpy.float64 is a Python float.
        db.set_price_model(
            "DECK", [PriceModelSegment(date(2026, 1, 1), numpy.float64(70.5), 3.0, 20.0)]
        )
        assert db.price_models("DECK")[0].oil == 70.5


# ── forecast inputs ──────────────────────────────────────────────────────────


@pytest.mark.parametrize("no_curve", [None, float("nan"), "", "   "])
def test_an_empty_type_curve_cell_is_a_decline_segment(tmp_path, no_curve):
    """A forecast that has been through pandas or a CSV comes back with NaN in
    ``type_curve``. That is no curve: the segment keeps its numbers."""
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_forecast("P1", "MAIN", Phase.OIL, [segment(type_curve=no_curve)])
        (row,) = db.forecasts("P1", "MAIN")
        assert (row.kind, row.rate_init) == (ForecastKind.DECLINE, 400.0)
    assert rows(
        path, "select type_curve, rate_init, decline_init, b_factor, decline_min from Forecast"
    ) == [(None, 400.0, 0.7, 1.1, 0.06)]


def test_a_forecast_survives_a_round_trip_through_a_dataframe(tmp_path):
    pandas = pytest.importorskip("pandas")
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_forecast("P1", "MAIN", Phase.OIL, [segment(), segment(start=date(2028, 1, 1))])
        frame = db.forecasts_df("P1", "MAIN")
        frame.to_csv(tmp_path / "forecast.csv", index=False)
        back = pandas.read_csv(tmp_path / "forecast.csv", parse_dates=["start"])
        db.set_forecast(
            "P1",
            "MAIN",
            Phase.OIL,
            [
                ForecastSegment(
                    row.start,
                    row.rate_init,
                    row.decline_init,
                    row.b_factor,
                    row.decline_min,
                    type_curve=row.type_curve,
                )
                for row in back.itertuples()
            ],
        )
        assert [(f.start, f.rate_init, f.kind) for f in db.forecasts("P1", "MAIN")] == [
            (date(2027, 1, 1), 400.0, ForecastKind.DECLINE),
            (date(2028, 1, 1), 400.0, ForecastKind.DECLINE),
        ]


@pytest.mark.parametrize("name", [7, False, 2.5, ["WC-A"]])
def test_a_type_curve_name_must_be_text(tmp_path, name):
    path = make(tmp_path)
    with Database.open(path) as db, pytest.raises(ValidationError, match="type_curve="):
        db.set_forecast("P1", "MAIN", Phase.OIL, [segment(type_curve=name)])


@pytest.mark.parametrize(("decline", "accepted"), [(-100.0, True), (-100.5, False), (-1e30, False)])
def test_an_incline_is_held_to_the_forecast_editors_floor(tmp_path, decline, accepted):
    """An incline's decline is at least -100 (-10,000%), the Forecast editor's
    lowest: it ramps to the next segment's rate, so a lower one changes nothing."""
    path = make(tmp_path)
    incline = segment(rate_init=50.0, decline_init=decline, decline_min=decline, b_factor=0.0)
    after = segment(start=date(2028, 1, 1))
    with Database.open(path) as db:
        if accepted:
            db.set_forecast("P1", "MAIN", Phase.OIL, [incline, after])
            assert [f.decline_init for f in db.forecasts("P1", "MAIN")] == [decline, 0.7]
        else:
            with pytest.raises(ValidationError, match=r"at least -100 \(-10,000%\)"):
                db.set_forecast("P1", "MAIN", Phase.OIL, [incline, after])
            assert db.forecasts("P1", "MAIN") == []


def test_an_incline_followed_by_a_type_curve_is_rejected(tmp_path):
    """An incline ramps up to the next segment's rate, and a type-curve
    segment has none, so the ramp would run to zero."""
    path = make(tmp_path)
    incline = segment(rate_init=100.0, decline_init=-0.5, decline_min=-0.5, b_factor=0.0)
    curve = ForecastSegment(date(2027, 7, 1), 500.0, 0.0, 0.0, 0.0, type_curve="WC-A")
    with Database.open(path) as db:
        with pytest.raises(ValidationError, match="followed by a type-curve segment"):
            db.set_forecast("P1", "MAIN", Phase.OIL, [curve, incline])
        assert db.forecasts("P1", "MAIN") == []
        db.set_forecast("P1", "MAIN", Phase.OIL, [incline, segment(start=date(2027, 7, 1))])
        assert len(db.forecasts("P1", "MAIN")) == 2


INCLINE = {"rate_init": 100.0, "decline_init": -0.5, "decline_min": -0.5, "b_factor": 0.0}


def test_a_lone_incline_is_rejected(tmp_path):
    """An incline ramps up to the next segment's rate. With no segment after
    it, Obsidian would run it as a 10% decline."""
    path = make(tmp_path)
    with Database.open(path) as db:
        with pytest.raises(ValidationError, match="is the last oil segment") as refused:
            db.set_forecast("P1", "MAIN", Phase.OIL, [segment(**INCLINE)])
        assert "2027-01-01" in str(refused.value)
        assert "add a decline segment after it" in str(refused.value)
    assert rows(path, "select count(*) from Forecast") == [(0,)]


def test_an_incline_as_the_last_of_several_segments_is_rejected(tmp_path):
    path = make(tmp_path)
    decline = segment()
    middle = segment(start=date(2027, 7, 1), **INCLINE)
    last = segment(start=date(2028, 1, 1), **INCLINE)
    with Database.open(path) as db:
        db.set_forecast("P1", "MAIN", Phase.OIL, [decline])
        for segments in ([decline, last], [decline, middle, last], [last, decline]):
            with pytest.raises(ValidationError, match="is the last oil segment") as refused:
                db.set_forecast("P1", "MAIN", Phase.OIL, segments)
            assert "2028-01-01" in str(refused.value), "the last by start date, in any order"
        assert [(f.start, f.rate_init) for f in db.forecasts("P1", "MAIN")] == [
            (date(2027, 1, 1), 400.0)
        ], "nothing was replaced"


def test_an_incline_followed_by_a_decline_segment_is_accepted(tmp_path):
    path = make(tmp_path)
    incline = segment(**INCLINE)
    with Database.open(path) as db:
        # Passed last, but it starts first: the order of start dates decides.
        db.set_forecast("P1", "MAIN", Phase.OIL, [segment(start=date(2027, 7, 1)), incline])
        assert [
            (f.start, f.kind, f.rate_init, f.decline_init, f.b_factor, f.decline_min)
            for f in db.forecasts("P1", "MAIN")
        ] == [
            (date(2027, 1, 1), ForecastKind.DECLINE, 100.0, -0.5, 0.0, -0.5),
            (date(2027, 7, 1), ForecastKind.DECLINE, 400.0, 0.7, 1.1, 0.06),
        ]
    assert rows(
        path, "select start, rate_init, decline_init, b_factor, decline_min from Forecast"
    ) == [
        ("2027-01-01", 100.0, -0.5, 0.0, -0.5),
        ("2027-07-01", 400.0, 0.7, 1.1, 0.06),
    ]


@pytest.mark.parametrize("phase", list(Phase))
def test_an_incline_needs_a_later_segment_of_its_own_phase(tmp_path, phase):
    """A later segment of another phase, or of another forecast model or well,
    is not the segment an incline ramps up to."""
    path = make(tmp_path)
    later = segment(start=date(2027, 7, 1))
    with Database.open(path) as db:
        for other in Phase:
            if other is not phase:
                db.set_forecast("P1", "MAIN", other, [later])
        db.set_forecast("P1", "OTHER", phase, [later])
        db.set_forecast("P2", "MAIN", phase, [later])
        with pytest.raises(ValidationError, match=f"is the last {phase.value.lower()} segment"):
            db.set_forecast("P1", "MAIN", phase, [segment(**INCLINE)])
        assert {f.phase for f in db.forecasts("P1", "MAIN")} == set(Phase) - {phase}, (
            "the other phases are as they were"
        )
        db.set_forecast("P1", "MAIN", phase, [segment(**INCLINE), later])
        assert len([f for f in db.forecasts("P1", "MAIN") if f.phase is phase]) == 2


def test_a_file_that_already_holds_a_lone_incline_still_reads(tmp_path):
    """The rule is on what the library writes. A lone incline already in a
    file reads as it is stored, and can be replaced or deleted."""
    path = make(tmp_path)
    exec_sql(
        path,
        [
            "insert into Forecast (prop_id, model, phase, start, type_curve, rate_init, "
            "decline_init, b_factor, decline_min) "
            "values ('P1', 'MAIN', 'OIL', '2027-01-01', NULL, 100.0, -0.5, 0.0, -0.5)"
        ],
    )
    with Database.open(path) as db:
        (row,) = db.forecasts("P1", "MAIN")
        assert (row.start, row.kind, row.phase) == (
            date(2027, 1, 1),
            ForecastKind.DECLINE,
            Phase.OIL,
        )
        assert (row.rate_init, row.decline_init, row.b_factor, row.decline_min) == (
            100.0,
            -0.5,
            0.0,
            -0.5,
        )
        db.set_forecast("P1", "MAIN", Phase.GAS, [segment()])
        assert len(db.forecasts("P1", "MAIN")) == 2, "another phase is written beside it"
        later = segment(start=date(2027, 7, 1))
        db.set_forecast("P1", "MAIN", Phase.OIL, [segment(**INCLINE), later])
        assert len(db.forecasts("P1", "MAIN")) == 3


def test_an_incline_is_stored_with_one_decline(tmp_path):
    """Two declines that differ only past the fourth decimal are one incline;
    rounding each on its own would store two different declines, which
    Obsidian does not read as an incline."""
    path = make(tmp_path)
    incline = segment(decline_init=-0.12345, decline_min=-0.1234495, b_factor=0.0)
    with Database.open(path) as db:
        db.set_forecast("P1", "MAIN", Phase.OIL, [incline, segment(start=date(2027, 7, 1))])
    assert rows(
        path,
        "select decline_init, b_factor, decline_min from Forecast where start = '2027-01-01'",
    ) == [(-0.1235, 0.0, -0.1235)]


@pytest.mark.parametrize("model", [None, "", "   ", "\t", "A<>B", 5])
def test_a_forecast_needs_a_model_name(tmp_path, model):
    path = make(tmp_path)
    with Database.open(path) as db:
        with pytest.raises(ValidationError, match="set_forecast: model"):
            db.set_forecast("P1", model, Phase.OIL, [segment()])
    assert rows(path, "select count(*) from Forecast") == [(0,)]


def test_a_forecast_cannot_start_before_1950(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        with pytest.raises(ValidationError, match="starts before 1950"):
            db.set_forecast("P1", "MAIN", Phase.OIL, [segment(start=date(1949, 12, 31))])
        with pytest.raises(ValidationError, match="starts before 1950"):
            curve = ForecastSegment(date(1900, 1, 1), 0.0, 0.0, 0.0, 0.0, type_curve="WC-A")
            db.set_forecast("P1", "MAIN", Phase.OIL, [curve])
        db.set_forecast("P1", "MAIN", Phase.OIL, [segment(start=date(1950, 1, 1))])
        assert db.forecasts("P1", "MAIN")[0].start == date(1950, 1, 1)


def test_two_forecast_segments_on_one_day_are_rejected_whatever_the_time(tmp_path):
    path = make(tmp_path)
    same_day = [segment(start=datetime(2027, 1, 1, 6)), segment(start=datetime(2027, 1, 1, 18))]
    with Database.open(path) as db:
        with pytest.raises(ValidationError, match="two segments start on 2027-01-01"):
            db.set_forecast("P1", "MAIN", Phase.OIL, same_day)


def test_forecast_errors_name_the_field_and_the_value(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        with pytest.raises(ValidationError, match=r"decline_init=1\.2 and decline_min=0\.06"):
            db.set_forecast("P1", "MAIN", Phase.OIL, [segment(decline_init=1.2)])
        with pytest.raises(ValidationError, match=r"decline_init=-0\.4 and decline_min=0\.06"):
            db.set_forecast("P1", "MAIN", Phase.OIL, [segment(decline_init=-0.4)])


# ── tax rates and yields ─────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("rate", "stored"),
    [
        (0.07125, 0.0713),  # exact halves: Obsidian rounds these up
        (0.00045, 0.0005),
        (0.00005, 0.0001),
        (0.04625, 0.0463),
        (0.046, 0.046),
        (0.5, 0.5),
        (0.0, 0.0),
        (0.123449, 0.1234),
    ],
)
def test_a_tax_rate_is_rounded_as_obsidian_rounds_it(tmp_path, rate, stored):
    assert _stored_tax_rate(rate) == stored
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_tax_model("SEV", [tax(sev_tax_oil=rate, ad_valorem_tax=rate)])
    assert rows(
        path, "select sev_tax_oil, ad_valorum_tax from TaxModel where tax_model_name = 'SEV'"
    ) == [(stored, stored)]


@pytest.mark.parametrize("ngl_yield", [500.01, 600.0, -0.1])
def test_ngl_yield_outside_0_to_500_is_rejected(tmp_path, ngl_yield):
    path = make(tmp_path)
    with Database.open(path) as db:
        with pytest.raises(ValidationError, match="from 0 to 500"):
            db.set_shrink_yield_model("SY", gas_shrink_frac=0.1, ngl_yield_bbl_mmscf=ngl_yield)
        db.set_shrink_yield_model("SY", gas_shrink_frac=0.1, ngl_yield_bbl_mmscf=500.0)
        assert db.shrink_yield_models("SY")[0].ngl_yield_bbl_mmscf == 500.0


# ── the month-0 copy ─────────────────────────────────────────────────────────


def test_one_age_based_expense_segment_after_month_0_is_stored_as_two(tmp_path):
    """The month-0 copy is added before the single-segment rule is applied, so
    this model is not SIMPLE."""
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_expense_model("LOE", [expense(AGED, age_months=12)])
        db.set_tax_model("SEV", [tax(AGED_TAX, age_months=12)])
    assert rows(path, "select model_type from ExpenseModel where exp_model_name = 'LOE'") == [
        ("AGEBASED(0)",),
        ("AGEBASED(12)",),
    ]
    assert rows(path, "select model_type from TaxModel where tax_model_name = 'SEV'") == [
        ("SIMPLE",)
    ]


def test_the_segment_count_error_explains_the_month_0_copy(tmp_path):
    path = make(tmp_path)
    with Database.open(path, change_log=False) as db:
        db.set_expense_model("LOE", [expense(DATED, start_date=date(2026, 1, 1))])
    exec_sql(
        path,
        [
            "insert into EconModelFieldRefs values ('Expense', 'LOE', 'SIMPLE', 'fixed_monthly', 'A')"
        ],
    )
    with Database.open(path) as db:
        with pytest.raises(ValidationError, match="the 1 you passed plus the month-0 copy"):
            db.set_expense_model("LOE", [expense(AGED, age_months=6)])
        with pytest.raises(ValidationError, match=r"\(this call has 2\)"):
            db.set_expense_model(
                "LOE", [expense(AGED, age_months=0), expense(AGED, 7000.0, age_months=6)]
            )


# ── every field, every bound ─────────────────────────────────────────────────

NOT_A_NUMBER = [math.nan, math.inf, None, "75", True]


@pytest.mark.parametrize("bad", NOT_A_NUMBER)
@pytest.mark.parametrize("field", ["oil", "gas", "ngl"])
def test_a_price_that_is_not_a_number_is_rejected(tmp_path, field, bad):
    path = make(tmp_path)
    values = {"oil": 70.0, "gas": 3.0, "ngl": 20.0, field: bad}
    with Database.open(path) as db, pytest.raises(ValidationError, match=field):
        db.set_price_model("DECK", [PriceModelSegment(date(2026, 1, 1), **values)])


@pytest.mark.parametrize("bad", NOT_A_NUMBER)
@pytest.mark.parametrize(
    "field", ["fixed_monthly", "variable_oil", "variable_gas", "variable_water"]
)
def test_an_expense_that_is_not_a_number_is_rejected(tmp_path, field, bad):
    path = make(tmp_path)
    values = dict.fromkeys(("fixed_monthly", "variable_oil", "variable_gas", "variable_water"), 1.0)
    values[field] = bad
    with Database.open(path) as db, pytest.raises(ValidationError, match=field):
        db.set_expense_model("LOE", [ExpenseModelSegment(ExpenseModelKind.SIMPLE, **values)])


@pytest.mark.parametrize("bad", NOT_A_NUMBER)
@pytest.mark.parametrize("field", ["oil_diff", "gas_diff", "ngl_diff"])
def test_a_differential_that_is_not_a_number_is_rejected(tmp_path, field, bad):
    path = make(tmp_path)
    changed = dataclasses.replace(diff(date(2026, 1, 1)), **{field: bad})
    with Database.open(path) as db, pytest.raises(ValidationError, match=field):
        db.set_diff_model("BASIS", [changed])


def test_every_tax_rate_is_rounded_to_four_decimals(tmp_path):
    path = make(tmp_path)
    rate = 0.0461234
    with Database.open(path) as db:
        db.set_tax_model(
            "SEV",
            [tax(sev_tax_oil=rate, sev_tax_gas=rate, sev_tax_ngl=rate, ad_valorem_tax=rate)],
        )
        back = db.tax_models("SEV")[0]
    assert (back.sev_tax_oil, back.sev_tax_gas, back.sev_tax_ngl, back.ad_valorem_tax) == (
        0.0461,
    ) * 4


def test_every_differential_is_rounded_to_four_decimals(tmp_path):
    path = make(tmp_path)
    changed = dataclasses.replace(
        diff(date(2026, 1, 1), -2.123456), gas_diff=0.876543, ngl_diff=0.123456
    )
    with Database.open(path) as db:
        db.set_diff_model("BASIS", [changed])
    assert rows(
        path, "select oil_diff, gas_diff, ngl_diff from DiffModel where diff_model_name = 'BASIS'"
    ) == [(-2.1235, 0.8765, 0.1235)]


def test_a_forecast_decline_that_rounds_to_one_is_saved_just_under_it(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_forecast(
            "P1", "MAIN", Phase.OIL, [segment(decline_init=0.99996, decline_min=0.99996)]
        )
    assert rows(path, "select decline_init, decline_min from Forecast") == [(0.9999, 0.9999)]


@pytest.mark.parametrize(
    ("changes", "says"),
    [
        ({"decline_min": 1.0}, "below 1"),
        ({"decline_init": -0.4, "decline_min": 0.06, "b_factor": 0.0}, "incline"),
        ({"decline_init": -0.4, "decline_min": -0.4, "b_factor": 0.3}, "incline"),
        ({"decline_init": -0.4, "decline_min": -0.41, "b_factor": 0.0}, "incline"),
    ],
)
def test_forecast_bounds_at_their_edges(tmp_path, changes, says):
    path = make(tmp_path)
    with Database.open(path) as db, pytest.raises(ValidationError, match=says):
        db.set_forecast("P1", "MAIN", Phase.OIL, [segment(**changes)])


def test_a_mid_month_differential_segment_keeps_its_months_condensate(tmp_path):
    path = make(tmp_path)
    condensate_rows(path, ("2026-04-01", "DOLLAR", -4.5))
    with Database.open(path) as db:
        db.set_diff_model("BASIS", [diff(date(2026, 4, 15))])
    assert rows(path, CONDENSATE) == [("2026-04-01", "DOLLAR", -4.5)]


def test_an_age_based_expense_model_starting_at_month_1_gets_a_month_0_copy(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_expense_model("LOE", [expense(AGED, age_months=1)])
    assert rows(
        path, "select model_type from ExpenseModel where exp_model_name = 'LOE' order by rowid"
    ) == [("AGEBASED(0)",), ("AGEBASED(1)",)]


@pytest.mark.parametrize("name", [None, 5])
def test_a_model_name_that_is_not_text_is_rejected(tmp_path, name):
    path = make(tmp_path)
    with Database.open(path) as db, pytest.raises(ValidationError, match="non-empty"):
        db.set_price_model(name, [PriceModelSegment(date(2026, 1, 1), 70.0, 3.0, 20.0)])


@pytest.mark.parametrize("rate", [False, "0.05", 0.50004])
def test_a_tax_rate_that_is_not_a_number_or_is_just_over_one_half_is_rejected(tmp_path, rate):
    path = make(tmp_path)
    with Database.open(path) as db, pytest.raises(ValidationError, match="between 0 and 0.5"):
        db.set_tax_model("SEV", [tax(sev_tax_oil=rate)])


def test_a_zero_ngl_yield_is_accepted(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_shrink_yield_model("DRY", gas_shrink_frac=1.0, ngl_yield_bbl_mmscf=0.0)
        assert db.shrink_yield_models("DRY")[0].ngl_yield_bbl_mmscf == 0.0


@pytest.mark.parametrize("bad", [-0.5, "10", True])
def test_an_ngl_yield_that_is_negative_or_not_a_number_is_rejected(tmp_path, bad):
    path = make(tmp_path)
    with Database.open(path) as db, pytest.raises(ValidationError, match="ngl_yield_bbl_mmscf"):
        db.set_shrink_yield_model("SY", gas_shrink_frac=0.9, ngl_yield_bbl_mmscf=bad)


@pytest.mark.parametrize("start", [{"age_months": 12}, {"start_date": date(2026, 1, 1)}])
def test_a_simple_tax_segment_with_a_start_is_rejected(tmp_path, start):
    path = make(tmp_path)
    with Database.open(path) as db, pytest.raises(ValidationError, match="SIMPLE segments reject"):
        db.set_tax_model("SEV", [tax(**start)])
