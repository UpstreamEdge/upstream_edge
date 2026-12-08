from __future__ import annotations

import sqlite3

import pytest
from conftest import create_attribute_schema

from upstream_edge.obsidian_db import Database, RsvCat


def test_open_close_context_and_path(tmp_path):
    db_path = tmp_path / "foundation.obsdb"
    sqlite3.connect(db_path).close()

    with Database.open(db_path) as db:
        assert db.path == db_path

    with pytest.raises(RuntimeError, match="Database is closed"):
        _ = db.wells()


def test_open_rejects_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError, match="does not create new files"):
        Database.open(tmp_path / "missing.obsdb")


def test_transaction_commits_and_rolls_back(tmp_path):
    db_path = tmp_path / "tx.obsdb"

    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute(
            "create table Main (prop_id text primary key, api_10 text, rsv_cat text not null, "
            'lease text, well_number text, field text, operator text, category text, "group" text, '
            "reservoir text, tvd real, md real, lateral_length real, spud text, completion text, "
            "first_prod text, state text, county text, surface_latitude real, surface_longitude real, "
            "bh_latitude real, bh_longitude real)"
        )
        conn.execute(
            "create table WellModels (prop_id text, scenario text, exp_model_name text, "
            "capex_model_name text, diff_model_name text, tax_model_name text, "
            "shrink_yield_model_name text, interest_model_name text)"
        )
        conn.execute(
            "create table Interest (prop_id text, model text, start text, wi_pct real, nri_pct real)"
        )
        conn.execute("create table Abandonment (prop_id text, model text, cost_gross real)")
        conn.execute("create table WellAttributes (prop_id text primary key)")
        conn.commit()
    finally:
        conn.close()

    with Database.open(db_path) as db:
        with db.transaction():
            db.add_well("P1", rsv_cat=RsvCat.PDP)

        assert db.well("P1") is not None

        with pytest.raises(ValueError), db.transaction():
            db.add_well("P2", rsv_cat=RsvCat.PDP)
            raise ValueError("boom")

        assert db.well("P2") is None


def _ended_by_sqlite(db: Database) -> None:
    """A writer whose error made SQLite end the transaction, as after a full disk."""
    with db._write_context() as conn:  # pyright: ignore[reportPrivateUsage]
        conn.execute("ROLLBACK")
        raise sqlite3.OperationalError("database or disk is full")


def test_a_transaction_sqlite_ended_raises_the_real_error_and_writes_nothing(tmp_path):
    db_path = tmp_path / "ended.obsdb"
    create_attribute_schema(db_path)

    with Database.open(db_path) as db:
        # Uncaught: the caller sees the error that ended it, not a failed ROLLBACK.
        with pytest.raises(sqlite3.OperationalError, match="disk is full"), db.transaction():
            db.add_well("P1", rsv_cat=RsvCat.PDP)
            _ended_by_sqlite(db)

        # Caught and carried on: the next write and the commit refuse, instead
        # of autocommitting a write the caller thought was in the transaction.
        with pytest.raises(RuntimeError, match="SQLite ended this transaction"):
            with db.transaction():
                db.add_well("P2", rsv_cat=RsvCat.PDP)
                with pytest.raises(sqlite3.OperationalError):
                    _ended_by_sqlite(db)
                db.add_well("P3", rsv_cat=RsvCat.PDP)
        with pytest.raises(RuntimeError, match="SQLite ended this transaction"):
            with db.transaction():
                with pytest.raises(sqlite3.OperationalError):
                    _ended_by_sqlite(db)

        assert [w.prop_id for w in db.wells()] == []
        with db.transaction():
            db.add_well("P4", rsv_cat=RsvCat.PDP)
        assert [w.prop_id for w in db.wells()] == ["P4"]


def test_nested_transaction_raises(tmp_path):
    db_path = tmp_path / "nested.obsdb"
    sqlite3.connect(db_path).close()

    with Database.open(db_path) as db, db.transaction():
        with pytest.raises(RuntimeError, match="transaction already open"):
            with db.transaction():
                pass
