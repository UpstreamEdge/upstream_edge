"""`database`: Which database Obsidian has open, and a new one made from an ARIES database: inspect
lists an ARIES database's scenarios, convert makes an Obsidian database from it (the conversion
report is the result), open opens an Obsidian database. A script's whole run from another program's
file: inspect, convert, open the result's database_path, then the other verbs. None of the three
reads or writes the database that is open, so none needs one, and database_id is never checked for
them.

Generated from Obsidian's API contract. Not edited by hand.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

from collections.abc import Sequence
from typing import Unpack

from ..app import BaseApp
from ..jobs import Job
from ..types import Common, DatabaseConvertResult, DatabaseInspectResult, DatabaseOpenResult

__all__ = ["Database", "DatabaseConvert", "DatabaseInspect", "DatabaseOpen"]


class DatabaseInspect:
    """`database inspect`: Read an ARIES database far enough to list and rank its scenarios and run
    settings, as the window does before its scenario picker; nothing is converted or written. It
    runs as a job (it can take a minute on a large database). Needs no open database. bad_args on
    path for a file that is not there, is not .mdb or .accdb, or is a PHDwin PHDWinOut export
    (convert that one in the window); busy while another program has the file open (its lock file is
    beside it): close it there and ask again. A job that cannot read the file (no Access driver, not
    an ARIES database) ends failed with the driver's or the reader's message.

    Reads: changes nothing in the open database or on screen. Runs as a job: this call waits for it
    (app.job_timeout, app.on_progress); `app.database.inspect.start(..)` returns the `Job` instead.

    Arguments:
        path: An absolute path to the ARIES database: an Access file, .mdb or .accdb, that no other
            program has open. A path on another computer is taken as a mapped drive letter, or as
            \\\\server\\share on the server the open database is on; any other server is bad_args.

    Returns:
        path: The ARIES database read.
        well_count: Wells (distinct PROPNUMs) it holds.
        scenarios: {name, recommended, forecast_model, price_deck, oneline_well_count, run_setting,
            notes} per ARIES scenario, best ranked first. recommended are the ones convert takes
            when it names none (the ones the window's picker opens with checked); forecast_model is
            the forecast model its forecasts convert to, price_deck the price deck most wells reach,
            oneline_well_count the wells ARIES holds a stored result for, run_setting the ARIES run
            setting paired with it (each null when there is none); notes say why it ranks where it
            does.
        scenarios_from_qualifiers: true when the database has no scenario table: the one scenario
            listed is the most common qualifier of each section.
        run_setting_options: What convert's run_setting takes: {name, description, effective_date
            (YYYY-MM, or null)} per ARIES run setting (setup).
        default_run_setting: The run setting convert takes when it names none and the default
            scenario is paired with none; null when the database has none.
        database_path: Where convert writes the Obsidian database: beside the ARIES database, under
            its name, as .obsdb.
        database_exists: Whether a file is already at database_path; convert is refused while one
            is.

    Example:
        # The scenarios and run settings of an ARIES database, ranked, and where convert would
        # write. A job.
        app.database.inspect(path="C:/deal/ARIES.accdb")
    """

    def __init__(self, app: BaseApp) -> None:
        self._app = app

    def __call__(
        self,
        *,
        path: str,
        **common: Unpack[Common],
    ) -> DatabaseInspectResult:
        """`database inspect`: Read an ARIES database far enough to list and rank its scenarios and
        run settings, as the window does before its scenario picker; nothing is converted or
        written. It runs as a job (it can take a minute on a large database). Needs no open
        database. bad_args on path for a file that is not there, is not .mdb or .accdb, or is a
        PHDwin PHDWinOut export (convert that one in the window); busy while another program has the
        file open (its lock file is beside it): close it there and ask again. A job that cannot read
        the file (no Access driver, not an ARIES database) ends failed with the driver's or the
        reader's message.

        Reads: changes nothing in the open database or on screen. Runs as a job: this call waits for
        it (app.job_timeout, app.on_progress); `app.database.inspect.start(..)` returns the `Job`
        instead.

        Arguments:
            path: An absolute path to the ARIES database: an Access file, .mdb or .accdb, that no
                other program has open. A path on another computer is taken as a mapped drive
                letter, or as \\\\server\\share on the server the open database is on; any other
                server is bad_args.

        Returns:
            path: The ARIES database read.
            well_count: Wells (distinct PROPNUMs) it holds.
            scenarios: {name, recommended, forecast_model, price_deck, oneline_well_count,
                run_setting, notes} per ARIES scenario, best ranked first. recommended are the ones
                convert takes when it names none (the ones the window's picker opens with checked);
                forecast_model is the forecast model its forecasts convert to, price_deck the price
                deck most wells reach, oneline_well_count the wells ARIES holds a stored result for,
                run_setting the ARIES run setting paired with it (each null when there is none);
                notes say why it ranks where it does.
            scenarios_from_qualifiers: true when the database has no scenario table: the one
                scenario listed is the most common qualifier of each section.
            run_setting_options: What convert's run_setting takes: {name, description,
                effective_date (YYYY-MM, or null)} per ARIES run setting (setup).
            default_run_setting: The run setting convert takes when it names none and the default
                scenario is paired with none; null when the database has none.
            database_path: Where convert writes the Obsidian database: beside the ARIES database,
                under its name, as .obsdb.
            database_exists: Whether a file is already at database_path; convert is refused while
                one is.

        Example:
            # The scenarios and run settings of an ARIES database, ranked, and where convert would
            # write. A job.
            app.database.inspect(path="C:/deal/ARIES.accdb")
        """
        return self.start(
            path=path,
            **common,
        ).wait(self._app.job_timeout, self._app.on_progress)

    def start(
        self,
        *,
        path: str,
        **common: Unpack[Common],
    ) -> Job[DatabaseInspectResult]:
        """`database inspect`, started and not waited for: the same call as
        `app.database.inspect(..)`, returned as a `Job` at once. `job.wait()` returns what that call
        returns; `job.status()` and `job.cancel()` ask about it and stop it.

        Arguments:
            path: An absolute path to the ARIES database: an Access file, .mdb or .accdb, that no
                other program has open. A path on another computer is taken as a mapped drive
                letter, or as \\\\server\\share on the server the open database is on; any other
                server is bad_args.
        """
        return self._app._start("database", {"action": "inspect", "path": path, **common}, action="inspect")


class DatabaseConvert:
    """`database convert`: Make an Obsidian database from an ARIES database, through the converter
    the window's From ARIES/PHDwin button runs: wells, production, forecasts under models named for
    the ARIES qualifiers, the scenarios asked with their econ models, capex, interests and run
    settings. It runs as a job; done with the conversion report once the file is whole. The new
    database is written beside the ARIES database under its name (ARIES.accdb makes ARIES.obsdb;
    inspect answers the path as database_path) and joins the start page's list; it is not opened
    (database open takes database_path) and the ARIES database is only read. Refused bad_args on
    path while a file is already at that place, as the window refuses it: move or rename one of the
    two. bad_args and busy for the file as inspect. Needs no open database, and the open one is not
    touched. cancel does not stop it: a conversion runs to its end.

    Changes at most what the window shows; nothing in the open database. Runs as a job: this call
    waits for it (app.job_timeout, app.on_progress); `app.database.convert.start(..)` returns the
    `Job` instead.

    Arguments:
        path: An absolute path to the ARIES database: an Access file, .mdb or .accdb, that no other
            program has open. A path on another computer is taken as a mapped drive letter, or as
            \\\\server\\share on the server the open database is on; any other server is bad_args.
        scenarios (optional): The ARIES scenarios to convert, by name as inspect answers them
            (letter case aside), each once; absent converts the recommended ones. A name the
            database does not have ends the job bad_args with the names it has as detail.choices,
            before anything is written.
        default_scenario (optional): The scenario that becomes Obsidian's MAIN and the one the app
            opens on: one of the scenarios converted. Absent: the best ranked of them.
        run_setting (optional): The ARIES run setting whose effective date the STANDARD run settings
            take, one of inspect's run_setting_options by name. Absent: the one paired with the
            default scenario, else inspect's default_run_setting.

    Returns:
        path: The ARIES database converted.
        database_path: The Obsidian database written; database open takes it.
        source_system: The program the source is from: ARIES.
        well_count: Wells written.
        wells_with_forecast_count: Wells with a forecast on any model.
        forecast_segment_count: Forecast segments written, over every model and phase.
        wells_with_capex_count: Wells with a capex line.
        capex_line_count: Capex lines written.
        wells_with_abandonment_count: Wells with an abandonment cost.
        price_model_count: Price models written.
        expense_model_count: Expense models written.
        tax_model_count: Tax models written.
        diff_model_count: Differential models written.
        shrink_yield_model_count: Shrink / yield models written.
        type_curve_count: Type curves written.
        scenarios: {name, default, forecast_model, price_model, run_setting} per scenario converted,
            the default first: default is the one MAIN mirrors; forecast_model and price_model are
            the models its Obsidian scenario points at, by the names forecast and models take;
            run_setting is the ARIES run setting it is paired with, or null.
        scenarios_not_converted: The scenarios of the ARIES database left out.
        default_scenario: The scenario MAIN mirrors and the app opens on.
        forecast_model: The default scenario's forecast model, the one the Forecast screen opens on
            (a converted database keeps its forecasts under models named for the ARIES qualifiers;
            MAIN may hold none). Null when no forecast was converted.
        run_setting: The ARIES run setting the STANDARD run settings were made from; null when the
            database has none.
        manual_review: {category, description, well_count, wells} per thing the conversion could not
            carry over as it was, for an engineer to look at; wells are the ids, sorted, at most 250
            (empty when only counted).
        warnings: {table, message, well_count, wells} per warning of the conversion, by the Obsidian
            table it is about; wells as in manual_review. They include the economic conventions of
            ARIES that Obsidian does not share and what was written in their place.

    Example:
        # Make C:/deal/ARIES.obsdb from two scenarios of the ARIES database, BASE2027 as MAIN;
        # without scenarios, the recommended ones. A job that answers the conversion report.
        app.database.convert(
            default_scenario="BASE2027",
            path="C:/deal/ARIES.accdb",
            scenarios=["BASE2027", "ROY2027"],
        )
    """

    def __init__(self, app: BaseApp) -> None:
        self._app = app

    def __call__(
        self,
        *,
        path: str,
        scenarios: Sequence[str] | None = None,
        default_scenario: str | None = None,
        run_setting: str | None = None,
        **common: Unpack[Common],
    ) -> DatabaseConvertResult:
        """`database convert`: Make an Obsidian database from an ARIES database, through the
        converter the window's From ARIES/PHDwin button runs: wells, production, forecasts under
        models named for the ARIES qualifiers, the scenarios asked with their econ models, capex,
        interests and run settings. It runs as a job; done with the conversion report once the file
        is whole. The new database is written beside the ARIES database under its name (ARIES.accdb
        makes ARIES.obsdb; inspect answers the path as database_path) and joins the start page's
        list; it is not opened (database open takes database_path) and the ARIES database is only
        read. Refused bad_args on path while a file is already at that place, as the window refuses
        it: move or rename one of the two. bad_args and busy for the file as inspect. Needs no open
        database, and the open one is not touched. cancel does not stop it: a conversion runs to its
        end.

        Changes at most what the window shows; nothing in the open database. Runs as a job: this
        call waits for it (app.job_timeout, app.on_progress); `app.database.convert.start(..)`
        returns the `Job` instead.

        Arguments:
            path: An absolute path to the ARIES database: an Access file, .mdb or .accdb, that no
                other program has open. A path on another computer is taken as a mapped drive
                letter, or as \\\\server\\share on the server the open database is on; any other
                server is bad_args.
            scenarios (optional): The ARIES scenarios to convert, by name as inspect answers them
                (letter case aside), each once; absent converts the recommended ones. A name the
                database does not have ends the job bad_args with the names it has as
                detail.choices, before anything is written.
            default_scenario (optional): The scenario that becomes Obsidian's MAIN and the one the
                app opens on: one of the scenarios converted. Absent: the best ranked of them.
            run_setting (optional): The ARIES run setting whose effective date the STANDARD run
                settings take, one of inspect's run_setting_options by name. Absent: the one paired
                with the default scenario, else inspect's default_run_setting.

        Returns:
            path: The ARIES database converted.
            database_path: The Obsidian database written; database open takes it.
            source_system: The program the source is from: ARIES.
            well_count: Wells written.
            wells_with_forecast_count: Wells with a forecast on any model.
            forecast_segment_count: Forecast segments written, over every model and phase.
            wells_with_capex_count: Wells with a capex line.
            capex_line_count: Capex lines written.
            wells_with_abandonment_count: Wells with an abandonment cost.
            price_model_count: Price models written.
            expense_model_count: Expense models written.
            tax_model_count: Tax models written.
            diff_model_count: Differential models written.
            shrink_yield_model_count: Shrink / yield models written.
            type_curve_count: Type curves written.
            scenarios: {name, default, forecast_model, price_model, run_setting} per scenario
                converted, the default first: default is the one MAIN mirrors; forecast_model and
                price_model are the models its Obsidian scenario points at, by the names forecast
                and models take; run_setting is the ARIES run setting it is paired with, or null.
            scenarios_not_converted: The scenarios of the ARIES database left out.
            default_scenario: The scenario MAIN mirrors and the app opens on.
            forecast_model: The default scenario's forecast model, the one the Forecast screen opens
                on (a converted database keeps its forecasts under models named for the ARIES
                qualifiers; MAIN may hold none). Null when no forecast was converted.
            run_setting: The ARIES run setting the STANDARD run settings were made from; null when
                the database has none.
            manual_review: {category, description, well_count, wells} per thing the conversion could
                not carry over as it was, for an engineer to look at; wells are the ids, sorted, at
                most 250 (empty when only counted).
            warnings: {table, message, well_count, wells} per warning of the conversion, by the
                Obsidian table it is about; wells as in manual_review. They include the economic
                conventions of ARIES that Obsidian does not share and what was written in their
                place.

        Example:
            # Make C:/deal/ARIES.obsdb from two scenarios of the ARIES database, BASE2027 as MAIN;
            # without scenarios, the recommended ones. A job that answers the conversion report.
            app.database.convert(
                default_scenario="BASE2027",
                path="C:/deal/ARIES.accdb",
                scenarios=["BASE2027", "ROY2027"],
            )
        """
        return self.start(
            path=path,
            scenarios=scenarios,
            default_scenario=default_scenario,
            run_setting=run_setting,
            **common,
        ).wait(self._app.job_timeout, self._app.on_progress)

    def start(
        self,
        *,
        path: str,
        scenarios: Sequence[str] | None = None,
        default_scenario: str | None = None,
        run_setting: str | None = None,
        **common: Unpack[Common],
    ) -> Job[DatabaseConvertResult]:
        """`database convert`, started and not waited for: the same call as
        `app.database.convert(..)`, returned as a `Job` at once. `job.wait()` returns what that call
        returns; `job.status()` and `job.cancel()` ask about it and stop it.

        Arguments:
            path: An absolute path to the ARIES database: an Access file, .mdb or .accdb, that no
                other program has open. A path on another computer is taken as a mapped drive
                letter, or as \\\\server\\share on the server the open database is on; any other
                server is bad_args.
            scenarios (optional): The ARIES scenarios to convert, by name as inspect answers them
                (letter case aside), each once; absent converts the recommended ones. A name the
                database does not have ends the job bad_args with the names it has as
                detail.choices, before anything is written.
            default_scenario (optional): The scenario that becomes Obsidian's MAIN and the one the
                app opens on: one of the scenarios converted. Absent: the best ranked of them.
            run_setting (optional): The ARIES run setting whose effective date the STANDARD run
                settings take, one of inspect's run_setting_options by name. Absent: the one paired
                with the default scenario, else inspect's default_run_setting.
        """
        return self._app._start(
            "database",
            {
                "action": "convert",
                "path": path,
                "scenarios": scenarios,
                "default_scenario": default_scenario,
                "run_setting": run_setting,
                **common,
            },
            action="convert",
        )


class DatabaseOpen:
    """`database open`: Open an Obsidian database, as dropping the file on the start page does: it
    joins the start page's list, the open database (if any) is closed in its favor, and the window
    shows it in Database mode. It runs as a job; done once it is loaded, with its name, database_id
    and well count. The well table's column filters stay on across the open, as they do in the
    window (a Show Only chip and the selection do not: they name wells of the database they were
    made in), so the new database can open showing fewer wells than it has: the result's shown_count
    says how many, and wells clear_filters shows them all. Until then state.reloading is true and
    every call that needs the database is busy. While another job runs, database open is itself
    busy: let the job end, or cancel it, first. Runs in Database mode (wrong_mode names switch_to;
    from the start page, with nothing open, the app is already there). The work after it is done in
    a Modeling mode: a call that needs one is wrong_mode with switch_to until mode is called, and
    the Python client makes that switch itself. A file that is not there or not an Obsidian database
    is bad_args on path; one that cannot be loaded ends the job failed, and the database that was
    open stays open. Opening the database that is already open loads it again. A caller that sends
    database_id on every call reads the new one from the result: this action never checks it.

    Changes at most what the window shows; nothing in the open database. Runs as a job: this call
    waits for it (app.job_timeout, app.on_progress); `app.database.open.start(..)` returns the `Job`
    instead.

    Arguments:
        path: An absolute path to the Obsidian database: an .obsdb file (or an older .db one). A
            path on another computer is taken as a mapped drive letter, or as \\\\server\\share on
            the server the open database is on; any other server is bad_args.

    Returns:
        database: The open database's file name: state.database.
        database_id: state.database_id: what a later call sends as database_id to say it is for this
            database. Null when the file's location could not be resolved yet; status answers it
            once it is.
        database_path: The open database's full path: state.database_path.
        well_count: Wells in it.
        shown_count: How many of them the well table shows: state.shown_count. Fewer than well_count
            when a column filter set before the open is still on; wells clear_filters shows every
            well.

    Example:
        # Open the database; done once it is loaded. A job.
        app.database.open(path="C:/deal/ARIES.obsdb")
    """

    def __init__(self, app: BaseApp) -> None:
        self._app = app

    def __call__(
        self,
        *,
        path: str,
        **common: Unpack[Common],
    ) -> DatabaseOpenResult:
        """`database open`: Open an Obsidian database, as dropping the file on the start page does:
        it joins the start page's list, the open database (if any) is closed in its favor, and the
        window shows it in Database mode. It runs as a job; done once it is loaded, with its name,
        database_id and well count. The well table's column filters stay on across the open, as they
        do in the window (a Show Only chip and the selection do not: they name wells of the database
        they were made in), so the new database can open showing fewer wells than it has: the
        result's shown_count says how many, and wells clear_filters shows them all. Until then
        state.reloading is true and every call that needs the database is busy. While another job
        runs, database open is itself busy: let the job end, or cancel it, first. Runs in Database
        mode (wrong_mode names switch_to; from the start page, with nothing open, the app is already
        there). The work after it is done in a Modeling mode: a call that needs one is wrong_mode
        with switch_to until mode is called, and the Python client makes that switch itself. A file
        that is not there or not an Obsidian database is bad_args on path; one that cannot be loaded
        ends the job failed, and the database that was open stays open. Opening the database that is
        already open loads it again. A caller that sends database_id on every call reads the new one
        from the result: this action never checks it.

        Changes at most what the window shows; nothing in the open database. Runs as a job: this
        call waits for it (app.job_timeout, app.on_progress); `app.database.open.start(..)` returns
        the `Job` instead.

        Arguments:
            path: An absolute path to the Obsidian database: an .obsdb file (or an older .db one). A
                path on another computer is taken as a mapped drive letter, or as \\\\server\\share
                on the server the open database is on; any other server is bad_args.

        Returns:
            database: The open database's file name: state.database.
            database_id: state.database_id: what a later call sends as database_id to say it is for
                this database. Null when the file's location could not be resolved yet; status
                answers it once it is.
            database_path: The open database's full path: state.database_path.
            well_count: Wells in it.
            shown_count: How many of them the well table shows: state.shown_count. Fewer than
                well_count when a column filter set before the open is still on; wells clear_filters
                shows every well.

        Example:
            # Open the database; done once it is loaded. A job.
            app.database.open(path="C:/deal/ARIES.obsdb")
        """
        return self.start(
            path=path,
            **common,
        ).wait(self._app.job_timeout, self._app.on_progress)

    def start(
        self,
        *,
        path: str,
        **common: Unpack[Common],
    ) -> Job[DatabaseOpenResult]:
        """`database open`, started and not waited for: the same call as `app.database.open(..)`,
        returned as a `Job` at once. `job.wait()` returns what that call returns; `job.status()` and
        `job.cancel()` ask about it and stop it.

        Arguments:
            path: An absolute path to the Obsidian database: an .obsdb file (or an older .db one). A
                path on another computer is taken as a mapped drive letter, or as \\\\server\\share
                on the server the open database is on; any other server is bad_args.
        """
        return self._app._start("database", {"action": "open", "path": path, **common}, action="open")


class Database:
    """`app.database`: Which database Obsidian has open, and a new one made from an ARIES database:
    inspect lists an ARIES database's scenarios, convert makes an Obsidian database from it (the
    conversion report is the result), open opens an Obsidian database. A script's whole run from
    another program's file: inspect, convert, open the result's database_path, then the other verbs.
    None of the three reads or writes the database that is open, so none needs one, and database_id
    is never checked for them."""

    def __init__(self, app: BaseApp) -> None:
        self._app = app
        self.inspect = DatabaseInspect(app)
        self.convert = DatabaseConvert(app)
        self.open = DatabaseOpen(app)
