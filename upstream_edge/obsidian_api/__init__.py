"""The running Obsidian, from Python: its Local API as typed calls.

    from upstream_edge.obsidian_api import App

    with App.connect(caller="econ_review.py", database="field.obsdb") as app:
        app.snapshot()                                           # a version to go back to
        wells = app.wells.list(wells={"set": "shown"}, columns=["operator", "reservoir"])
        table = app.economics.run(wells={"set": "shown"}, scenario="MAIN")
        print(table.fields, len(table))
        frame = table.to_df()                                    # pandas, when installed

Obsidian has to be running with *Local API for scripts and AI agents* switched
on in its Settings window. The API listens on this computer only. It does what
the screen does, through the same code: a call that the screen would refuse is
refused, with a reason and what to do about it.

- One namespace per verb, one call per action: `app.wells.list()` is the call
  `wells list`, and `app.snapshot()` the verb `snapshot`, which has no actions.
  Every argument is passed by keyword and is named as the contract names it.
- A call that answers rows returns a `Table`; any other returns the result as
  a dict. The shapes of the results and of the arguments that are objects are
  the TypedDicts in `types`, each named as the contract names it
  (`types.CapexItem`, `types.EconomicsRunResult`).
- A call that runs as a job waits for it. The same call with `.start`
  (`app.economics.run.start(..)`, `app.snapshot.start()`) returns the `Job` at
  once; `job.wait()` then returns what the waiting call returns.
- A refusal raises one of the errors in `errors`, one class per remedy; every
  error of the package is an `ObsidianApiError`.
- `app.call("verb", action="..", ..)` sends any verb by name: the way to one
  newer than this client.

While Obsidian has a database open, write to it through this API and not
through `upstream_edge.obsidian_db`: the app keeps its screen, its economics and
its change log in step with a write it made itself.

AI agents: read ``AGENTS.md`` (in the ``upstream_edge`` directory, one up from
this one) before writing a script.
"""

from . import errors, types
from ._generated import CONTRACT, App
from .errors import (
    AcknowledgeError,
    ApiVersionError,
    AskUserError,
    ConnectionLostError,
    ContractChangedWarning,
    FixRequestError,
    JobTimeoutError,
    NotRunningError,
    ObsidianApiError,
    ObsidianApiWarning,
    PrepareError,
    ProtocolError,
    RediscoverError,
    RefusedError,
    RetrySameRequestError,
    RetryThenAskUserError,
    RunningObsidian,
    SeveralRunningError,
    StopError,
    SwitchModeError,
    WaitError,
)
from .jobs import Job
from .tables import Table, TotalsTable

__all__ = [
    "CONTRACT",
    "AcknowledgeError",
    "ApiVersionError",
    "App",
    "AskUserError",
    "ConnectionLostError",
    "ContractChangedWarning",
    "FixRequestError",
    "Job",
    "JobTimeoutError",
    "NotRunningError",
    "ObsidianApiError",
    "ObsidianApiWarning",
    "PrepareError",
    "ProtocolError",
    "RediscoverError",
    "RefusedError",
    "RetrySameRequestError",
    "RetryThenAskUserError",
    "RunningObsidian",
    "SeveralRunningError",
    "StopError",
    "SwitchModeError",
    "Table",
    "TotalsTable",
    "WaitError",
    "errors",
    "types",
]
