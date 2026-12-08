"""Names ignore letter case and outer spaces: ``main`` is ``MAIN``.

A name that differs from a stored one only by letter case, or by spaces around
it, is that stored name, in every reader and writer. A new name is stored
without its outer spaces. A file that already holds both ``main`` and ``MAIN``
keeps both, each reached by its exact spelling.
"""

from __future__ import annotations

import sqlite3
import struct
from datetime import date

import pytest
from conftest import (
    change_log,
    create_bookkeeping_schema,
    create_core_schema,
    create_field_refs_schema,
    create_scenario_schema,
    create_settings_schema,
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
    DuplicateError,
    ExpenseModelKind,
    ExpenseModelSegment,
    ForecastSegment,
    InterestSegment,
    MissingTableError,
    ModelFieldRefWarning,
    ModelNotFoundError,
    Phase,
    PriceModelSegment,
    RsvCat,
    TaxModelKind,
    TaxModelSegment,
    ValidationError,
)

# How a stored name such as "STRIP" can be typed and still be that name.
SPELLINGS = (str.lower, str.title, lambda name: f"  {name} ", lambda name: f"\t{name.lower()}\n")


def make(tmp_path):
    """Scenario MAIN, the models STRIP, OPEX, TAX, DIFF and SY, the run settings
    Budget, and two wells with their MAIN interest and abandonment rows."""
    path = tmp_path / "names.obsdb"
    create_scenario_schema(path)
    seed_models(path)
    create_bookkeeping_schema(path)
    create_settings_schema(path)
    create_field_refs_schema(path)
    exec_sql(
        path,
        [
            (
                "insert into RunSettings values (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                ("Budget", "2026-03-01", "EconLimit", "NoDelay", 0, 0.0, 0, "", ""),
            )
        ],
    )
    with Database.open(path, change_log=False) as db:
        for prop_id in ("P1", "P2"):
            db.add_well(prop_id, rsv_cat=RsvCat.PDP)
    return path


def rows(path, sql, *args):
    conn = sqlite3.connect(path)
    try:
        return conn.execute(sql, args).fetchall()
    finally:
        conn.close()


def names(path, table, column):
    """The distinct names a table holds, in name order."""
    return [row[0] for row in rows(path, f"select distinct {column} from {table} order by 1")]


def price(oil: float) -> list[PriceModelSegment]:
    return [PriceModelSegment(date(2026, 1, 1), oil, 3.0, 20.0)]


def expense(fixed: float) -> list[ExpenseModelSegment]:
    return [ExpenseModelSegment(ExpenseModelKind.SIMPLE, fixed, 1.0, 1.0, 1.0)]


def tax(rate: float) -> list[TaxModelSegment]:
    return [TaxModelSegment(TaxModelKind.SIMPLE, rate, rate, rate, rate)]


def diff(oil: float) -> list[DiffModelSegment]:
    return [
        DiffModelSegment(
            date(2026, 1, 1), DiffType.DOLLAR, oil, DiffType.FRACTION, 0.8, DiffType.FRACTION, 0.4
        )
    ]


def decline(rate: float, start: date = date(2026, 3, 1)) -> list[ForecastSegment]:
    return [ForecastSegment(start, rate, 0.5, 1.0, 0.06)]


# ── shared models: a write under another spelling replaces the stored model ──


@pytest.mark.parametrize("spell", SPELLINGS)
def test_set_price_model_replaces_the_stored_model(tmp_path, spell):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_price_model(spell("STRIP"), price(55.0))
        assert [(p.name, p.oil) for p in db.price_models(spell("STRIP"))] == [("STRIP", 55.0)]
    assert names(path, "PriceModel", "price_model_name") == ["STRIP"]
    assert rows(path, "select count(*) from PriceModel") == [(1,)]


@pytest.mark.parametrize("spell", SPELLINGS)
def test_set_expense_model_replaces_the_stored_model(tmp_path, spell):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_expense_model(spell("OPEX"), expense(9.0))
        read = db.expense_models(spell("OPEX"))
        assert [(m.name, m.fixed_monthly) for m in read] == [("OPEX", 9.0)]
    assert names(path, "ExpenseModel", "exp_model_name") == ["OPEX"]
    assert rows(path, "select count(*) from ExpenseModel") == [(1,)]


@pytest.mark.parametrize("spell", SPELLINGS)
def test_set_tax_model_replaces_the_stored_model(tmp_path, spell):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_tax_model(spell("TAX"), tax(0.05))
        assert [(m.name, m.sev_tax_oil) for m in db.tax_models(spell("TAX"))] == [("TAX", 0.05)]
    assert names(path, "TaxModel", "tax_model_name") == ["TAX"]
    assert rows(path, "select count(*) from TaxModel") == [(1,)]


@pytest.mark.parametrize("spell", SPELLINGS)
def test_set_diff_model_replaces_the_stored_model(tmp_path, spell):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_diff_model(spell("DIFF"), diff(-2.5))
        assert [(m.name, m.oil_diff) for m in db.diff_models(spell("DIFF"))] == [("DIFF", -2.5)]
    assert names(path, "DiffModel", "diff_model_name") == ["DIFF"]
    assert rows(path, "select count(*) from DiffModel") == [(1,)]


@pytest.mark.parametrize("spell", SPELLINGS)
def test_set_shrink_yield_model_replaces_the_stored_model(tmp_path, spell):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_shrink_yield_model(spell("SY"), gas_shrink_frac=0.2, ngl_yield_bbl_mmscf=50.0)
        read = db.shrink_yield_models(spell("SY"))
        assert [(m.name, m.gas_shrink_frac) for m in read] == [("SY", 0.2)]
    assert names(path, "ShrinkYieldModel", "shrink_yield_model_name") == ["SY"]


def test_a_shared_model_is_deleted_under_another_spelling(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.delete_price_model("strip", confirm=True)
        db.delete_expense_model(" Opex ", confirm=True)
        db.delete_tax_model("tax", confirm=True)
        db.delete_diff_model("Diff", confirm=True)
        db.delete_shrink_yield_model("sy ", confirm=True)
    for table in ("PriceModel", "ExpenseModel", "TaxModel", "DiffModel", "ShrinkYieldModel"):
        assert rows(path, f"select count(*) from {table}") == [(0,)], table


def test_the_change_history_names_the_stored_spelling(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_price_model("strip", price(55.0))
        db.set_forecast("P1", "MAIN", Phase.OIL, decline(100.0))
        db.set_forecast("P1", " main", Phase.GAS, decline(500.0))
    assert [(table, well, detail) for table, well, detail, _, _ in change_log(path)] == [
        ("PriceModel", None, "STRIP"),
        ("Forecast", "P1", "MAIN"),
    ]


def test_field_references_stay_with_a_model_written_under_another_spelling(tmp_path):
    path = make(tmp_path)
    ref = ("Expense", "OPEX", "SIMPLE", "fixed_monthly", "WellOpex")
    exec_sql(path, [("insert into EconModelFieldRefs values (?, ?, ?, ?, ?)", ref)])
    with Database.open(path) as db:
        with pytest.warns(ModelFieldRefWarning):
            db.set_expense_model("opex", expense(9.0))
        assert [(r.name, r.field, r.column) for r in db.model_field_refs(name=" Opex ")] == [
            ("OPEX", "fixed_monthly", "WellOpex")
        ]
        assert field_refs(path) == [ref]
        db.delete_expense_model("opex", confirm=True)
    assert field_refs(path) == []


# ── a new name ───────────────────────────────────────────────────────────────


def test_a_new_name_is_stored_without_its_outer_spaces(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_price_model("  Deck ", price(60.0))
        db.set_expense_model(" Lease ", expense(2.0))
        db.set_tax_model("\tState\n", tax(0.04))
        db.set_diff_model(" Basin", diff(-1.0))
        db.set_shrink_yield_model("Plant ", gas_shrink_frac=0.1, ngl_yield_bbl_mmscf=10.0)
        db.create_scenario("  Upside ")
        db.set_forecast("P1", " Type A ", Phase.OIL, decline(100.0))
        db.set_interest("P1", " Farmout ", [InterestSegment(date(2026, 1, 1), 50.0, 40.0)])
        db.set_capex("P1", " Refrac ", [CapexItem(date(2026, 1, 1), CapexJobType.DRILLING, 1.0)])
        db.set_abandonment("P1", " Plug ", 5.0)
    assert "Deck" in names(path, "PriceModel", "price_model_name")
    assert "Lease" in names(path, "ExpenseModel", "exp_model_name")
    assert "State" in names(path, "TaxModel", "tax_model_name")
    assert "Basin" in names(path, "DiffModel", "diff_model_name")
    assert "Plant" in names(path, "ShrinkYieldModel", "shrink_yield_model_name")
    assert names(path, "Scenario", "scenario") == ["MAIN", "Upside"]
    assert names(path, "Forecast", "model") == ["Type A"]
    assert names(path, "Interest", "model") == ["Farmout", "MAIN"]
    assert names(path, "Capex", "model") == ["Refrac"]
    assert names(path, "Abandonment", "model") == ["MAIN", "Plug"]


def test_a_name_that_matches_nothing_reads_nothing(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        assert db.price_models("strip2") == []
        assert db.expense_models("OPE") == []
        assert db.scenarios("MAIN 2") == []
        assert db.forecasts(model="main") == []


# ── scenarios ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("name", ["main", "Main", " MAIN ", "\tmain"])
def test_create_scenario_refuses_a_name_that_differs_only_by_case(tmp_path, name):
    path = make(tmp_path)
    with Database.open(path) as db, pytest.raises(DuplicateError, match="'MAIN'"):
        db.create_scenario(name)
    assert names(path, "Scenario", "scenario") == ["MAIN"]


def test_create_scenario_copies_from_a_scenario_named_in_another_case(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_well_models("P1", "MAIN", expense_model="OPEX")
        db.create_scenario("New", copy_from=" main")
        assert [(s.name, s.forecast_model, s.price_model) for s in db.scenarios("new")] == [
            ("New", "BASE", "STRIP")
        ]
        copied = db.well_models(scenario="NEW")
        assert [(w.prop_id, w.scenario, w.expense_model) for w in copied] == [
            ("P1", "New", "OPEX"),
            ("P2", "New", "MAIN"),
        ]


@pytest.mark.parametrize("name", ["main", "Main", " MAIN "])
def test_delete_scenario_refuses_main_in_any_case(tmp_path, name):
    path = make(tmp_path)
    with Database.open(path) as db:
        with pytest.raises(ValidationError, match="MAIN scenario cannot be deleted"):
            db.delete_scenario(name, confirm=True)
    assert names(path, "Scenario", "scenario") == ["MAIN"]
    assert rows(path, "select count(*) from WellModels") == [(2,)]


def test_delete_scenario_still_refuses_main_where_the_file_spells_it_another_way(tmp_path):
    path = make(tmp_path)
    exec_sql(path, ["update Scenario set scenario = 'Main'"])
    with Database.open(path) as db:
        with pytest.raises(ValidationError, match="MAIN scenario cannot be deleted"):
            db.delete_scenario("MAIN", confirm=True)
    assert names(path, "Scenario", "scenario") == ["Main"]


def test_delete_scenario_deletes_the_stored_scenario(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.create_scenario("Upside", copy_from="MAIN")
        db.delete_scenario(" UPSIDE", confirm=True)
        assert db.well_models(scenario="Upside") == []
    assert names(path, "Scenario", "scenario") == ["MAIN"]
    assert names(path, "WellModels", "scenario") == ["MAIN"]


def test_set_scenario_stores_the_stored_spellings(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_forecast("P1", "Type A", Phase.OIL, decline(100.0))
        db.set_price_model("Deck", price(60.0))
        db.set_scenario("main", forecast_model=" type a", price_model="DECK ")
    assert rows(path, "select * from Scenario") == [("MAIN", "Type A", "Deck")]


def test_set_scenario_still_refuses_a_scenario_or_a_price_model_that_is_not_there(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        with pytest.raises(ModelNotFoundError, match="scenario not found"):
            db.set_scenario("upside", price_model="STRIP")
        with pytest.raises(ModelNotFoundError, match="does not exist"):
            db.set_scenario("main", price_model="deck")
    assert rows(path, "select * from Scenario") == [("MAIN", "BASE", "STRIP")]


def test_set_well_models_writes_the_stored_spellings(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_capex("P1", "Drill", [CapexItem(date(2026, 1, 1), CapexJobType.DRILLING, 1.0)])
        db.set_interest("P1", "Farmout", [InterestSegment(date(2026, 1, 1), 50.0, 40.0)])
        db.set_well_models(
            ["P1", "P2"],
            " main ",
            expense_model="opex",
            capex_model="DRILL",
            diff_model="Diff",
            tax_model=" tax",
            shrink_yield_model="sy",
            interest_model="farmout",
        )
        assert db.well_models("P1", "Main") == db.well_models("P1", "MAIN")
    assert rows(path, "select * from WellModels order by prop_id") == [
        ("P1", "MAIN", "OPEX", "Drill", "DIFF", "TAX", "SY", "Farmout"),
        ("P2", "MAIN", "OPEX", "Drill", "DIFF", "TAX", "SY", "Farmout"),
    ]


def test_set_well_models_still_refuses_a_model_that_is_not_there(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        with pytest.raises(ModelNotFoundError, match="does not exist"):
            db.set_well_models("P1", "main", expense_model="opex2")
        with pytest.raises(ModelNotFoundError, match="scenario not found"):
            db.set_well_models("P1", "upside", expense_model="opex")


# ── forecasts ────────────────────────────────────────────────────────────────


def test_set_forecast_writes_under_the_stored_model(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_forecast("P1", "MAIN", Phase.OIL, decline(100.0))
        # The same well and phase: a replace, not a second forecast.
        db.set_forecast("P1", "main", Phase.OIL, decline(200.0))
        # Another well and another phase: the name is the file's, not the well's.
        db.set_forecast("P2", " Main ", Phase.GAS, decline(900.0))
        read = db.forecasts(model="main")
        assert [(f.prop_id, f.model, f.phase, f.rate_init) for f in read] == [
            ("P1", "MAIN", Phase.OIL, 200.0),
            ("P2", "MAIN", Phase.GAS, 900.0),
        ]
        assert db.forecasts("P1", " Main") == db.forecasts("P1", "MAIN")
    assert names(path, "Forecast", "model") == ["MAIN"]
    assert rows(path, "select count(*) from Forecast") == [(2,)]


def test_a_forecast_model_that_holds_only_stored_volumes_is_a_stored_name(tmp_path):
    path = make(tmp_path)
    months = struct.pack("<2f", 10.0, 9.0)
    exec_sql(
        path,
        [
            (
                "insert into ForecastVolumes values (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                ("P1", "Run 1", "2026-01-01", months, months, months, "Simulation", "r", ""),
            )
        ],
    )
    with Database.open(path) as db:
        db.set_forecast("P1", "RUN 1", Phase.OIL, decline(100.0))
        read = db.forecasts(model="run 1")
        assert {f.model for f in read} == {"Run 1"}
        assert len(read) == 4, "three stored phases and the segment"
        db.delete_forecast(model=" run 1 ", confirm=True)
        assert db.forecasts() == []
    assert rows(path, "select count(*) from ForecastVolumes") == [(0,)]


def test_delete_forecast_deletes_the_stored_model(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_forecast("P1", "MAIN", Phase.OIL, decline(100.0))
        db.set_forecast("P1", "MAIN", Phase.GAS, decline(900.0))
        db.set_forecast("P1", "Other", Phase.OIL, decline(50.0))
        db.delete_forecast("P1", "main", Phase.GAS, confirm=True)
        assert [(f.model, f.phase) for f in db.forecasts()] == [
            ("MAIN", Phase.OIL),
            ("Other", Phase.OIL),
        ]
        db.delete_forecast(model=" Main", confirm=True)
        assert [f.model for f in db.forecasts()] == ["Other"]


# ── interest, capex and abandonment ──────────────────────────────────────────


def test_set_interest_replaces_the_stored_model(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_interest("P1", " main ", [InterestSegment(date(2026, 1, 1), 80.0, 60.0)])
        assert [(i.prop_id, i.model, i.wi_pct) for i in db.interest(model="Main")] == [
            ("P1", "MAIN", 80.0),
            ("P2", "MAIN", 100.0),
        ]
    # Not a new model: no second name, and no 0% rows for the other well.
    assert names(path, "Interest", "model") == ["MAIN"]
    assert rows(path, "select count(*) from Interest") == [(2,)]


def test_delete_interest_deletes_the_stored_model(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.delete_interest("P1", "main", confirm=True)
        assert [i.prop_id for i in db.interest()] == ["P2"]
        db.delete_interest(model="Main ", confirm=True)
        assert db.interest() == []


def test_capex_and_abandonment_share_their_model_names(tmp_path):
    path = make(tmp_path)
    item = CapexItem(date(2026, 1, 1), CapexJobType.DRILLING, 1000.0)
    with Database.open(path) as db:
        # No capex yet; the abandonment rows already name the model MAIN.
        db.set_capex("P1", "main", [item])
        db.set_capex("P1", " Main", [item, CapexItem(date(2026, 2, 1), CapexJobType.DRILLING, 5.0)])
        db.set_abandonment("P1", "main ", 5.0)
        assert [(c.model, c.cost_gross) for c in db.capex(model="main")] == [
            ("MAIN", 1000.0),
            ("MAIN", 5.0),
        ]
        assert [(a.prop_id, a.model, a.cost_gross) for a in db.abandonment(model="main")] == [
            ("P1", "MAIN", 5.0),
            ("P2", "MAIN", 100000.0),
        ]
        db.delete_capex("P1", "mAIN", confirm=True)
        assert db.capex() == []
    assert names(path, "Abandonment", "model") == ["MAIN"]
    assert rows(path, "select count(*) from Abandonment") == [(2,)]


# ── run settings ─────────────────────────────────────────────────────────────


def test_run_settings_are_read_and_set_under_another_spelling(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_run_settings(" BUDGET", effective_date=date(2027, 1, 1))
        assert [(s.name, s.effective_date) for s in db.run_settings("budget")] == [
            ("Budget", date(2027, 1, 1))
        ]
        with pytest.raises(ModelNotFoundError, match="run settings not found"):
            db.set_run_settings("budget 2", effective_date=date(2027, 1, 1))
    assert rows(path, "select settings_name, effective_date from RunSettings") == [
        ("Budget", "2027-01-01")
    ]


# ── readers ──────────────────────────────────────────────────────────────────


def test_readers_return_the_stored_model_for_another_spelling(tmp_path):
    path = make(tmp_path)
    with Database.open(path, read_only=True) as db:
        assert [m.name for m in db.price_models(" strip ")] == ["STRIP"]
        assert [m.name for m in db.expense_models("Opex")] == ["OPEX"]
        assert [m.name for m in db.tax_models("tax")] == ["TAX"]
        assert [m.name for m in db.diff_models("diff ")] == ["DIFF"]
        assert [m.name for m in db.shrink_yield_models("Sy")] == ["SY"]
        assert [s.name for s in db.scenarios("main")] == ["MAIN"]
        assert [w.prop_id for w in db.well_models(scenario=" Main")] == ["P1", "P2"]
        assert [i.model for i in db.interest("P1", "main")] == ["MAIN"]
        assert [a.model for a in db.abandonment("P1", "main")] == ["MAIN"]
        assert [s.name for s in db.run_settings("BUDGET")] == ["Budget"]


def test_a_reader_asked_for_a_name_still_reports_a_missing_table(tmp_path):
    path = tmp_path / "core.obsdb"
    create_core_schema(path)
    with Database.open(path, read_only=True) as db:
        with pytest.raises(MissingTableError):
            db.price_models("strip")
        with pytest.raises(MissingTableError):
            db.scenarios("main")
        # Forecast is there and ForecastVolumes is not: no names, no error.
        assert db.forecasts(model="main") == []


def test_a_wells_own_model_name_is_read_as_given(tmp_path):
    path = make(tmp_path)
    exec_sql(
        path,
        [
            (
                "insert into ExpenseModel values (?, 'SIMPLE', 10.0, 1.0, 2.0, 3.0)",
                ("MAIN<>P1",),
            )
        ],
    )
    with Database.open(path) as db:
        assert [m.name for m in db.expense_models("MAIN<>P1")] == ["MAIN<>P1"]
        assert db.expense_models("main<>P1") == []
        assert db.expense_models("MAIN<>p1") == []


# ── a file that already holds both spellings ─────────────────────────────────


def both(tmp_path):
    """`main` beside `MAIN`, as a file written before the rule can hold them:
    a price model, a scenario and a forecast model of each spelling."""
    path = make(tmp_path)
    with Database.open(path, change_log=False) as db:
        db.set_price_model("MAIN", price(70.0))
        db.set_forecast("P1", "MAIN", Phase.OIL, decline(100.0))
    exec_sql(
        path,
        [
            "insert into PriceModel values ('main', '2026-01-01', 40.0, 2.0, 10.0)",
            "insert into Scenario values ('main', 'BASE', 'STRIP')",
            (
                "insert into Forecast values "
                "('P1', 'main', 'OIL', '2026-03-01', NULL, 30.0, 0.5, 1.0, 0.06)"
            ),
        ],
    )
    return path


def test_each_exact_spelling_reads_its_own(tmp_path):
    path = both(tmp_path)
    with Database.open(path) as db:
        assert [(m.name, m.oil) for m in db.price_models("main")] == [("main", 40.0)]
        assert [(m.name, m.oil) for m in db.price_models("MAIN")] == [("MAIN", 70.0)]
        assert [(f.model, f.rate_init) for f in db.forecasts(model="main")] == [("main", 30.0)]
        assert [(f.model, f.rate_init) for f in db.forecasts(model="MAIN")] == [("MAIN", 100.0)]
        assert [s.name for s in db.scenarios("main")] == ["main"]
        assert [s.name for s in db.scenarios("MAIN")] == ["MAIN"]


def test_each_exact_spelling_writes_its_own(tmp_path):
    path = both(tmp_path)
    with Database.open(path) as db:
        db.set_price_model("main", price(41.0))
        db.set_price_model(" MAIN ", price(71.0))
        db.set_forecast("P1", "main", Phase.OIL, decline(31.0))
        db.set_scenario("main", price_model="main")
    assert rows(path, "select price_model_name, oil from PriceModel order by 1") == [
        ("MAIN", 71.0),
        ("STRIP", 70.0),
        ("main", 41.0),
    ]
    assert rows(path, "select model, rate_init from Forecast order by 1") == [
        ("MAIN", 100.0),
        ("main", 31.0),
    ]
    assert rows(path, "select scenario, price_model_name from Scenario order by 1") == [
        ("MAIN", "STRIP"),
        ("main", "main"),
    ]


def test_a_third_spelling_is_the_first_of_the_two_in_name_order(tmp_path):
    path = both(tmp_path)
    with Database.open(path) as db:
        assert [m.name for m in db.price_models("Main")] == ["MAIN"]
        assert [f.model for f in db.forecasts(model=" mAIN")] == ["MAIN"]
        db.set_price_model("Main", price(72.0))
        with pytest.raises(DuplicateError, match="'MAIN'"):
            db.create_scenario("Main")
    assert rows(path, "select price_model_name, oil from PriceModel order by 1") == [
        ("MAIN", 72.0),
        ("STRIP", 70.0),
        ("main", 40.0),
    ]


def test_the_lowercase_scenario_of_a_file_with_both_can_be_deleted(tmp_path):
    path = both(tmp_path)
    with Database.open(path) as db:
        with pytest.raises(ValidationError, match="MAIN scenario cannot be deleted"):
            db.delete_scenario("Main", confirm=True)
        db.delete_scenario("main", confirm=True)
    assert names(path, "Scenario", "scenario") == ["MAIN"]


# ── letters outside A to Z ───────────────────────────────────────────────────


def test_case_is_ignored_for_letters_outside_a_to_z(tmp_path):
    path = make(tmp_path)
    with Database.open(path) as db:
        db.set_expense_model("Été", expense(1.0))
        db.set_expense_model("été", expense(2.0))
        db.set_expense_model(" ÉTÉ ", expense(3.0))
        assert [(m.name, m.fixed_monthly) for m in db.expense_models("ÉTÉ")] == [("Été", 3.0)]
        db.create_scenario("Été")
        with pytest.raises(DuplicateError, match="'Été'"):
            db.create_scenario("été")
        db.set_well_models("P1", "ÉTÉ", expense_model="été")
        assert [(w.scenario, w.expense_model) for w in db.well_models("P1", "été")] == [
            ("Été", "Été")
        ]
    assert names(path, "ExpenseModel", "exp_model_name") == ["OPEX", "Été"]


def test_a_phase_is_read_in_any_letter_case():
    """The running Obsidian writes a phase ``oil`` and reads any letter case;
    the library reads any letter case too and still writes ``OIL``."""
    from upstream_edge.obsidian_db import Phase

    for text, phase in (("oil", Phase.OIL), ("Gas", Phase.GAS), ("WATER", Phase.WATER)):
        assert Phase(text) is phase
        assert Phase(text).value == phase.name
    for wrong in ("", " oil", "condensate", 3, None):
        with pytest.raises(ValueError):
            Phase(wrong)
