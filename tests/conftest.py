from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def isolate_api_database(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.setenv("OBD_X_DATABASE_PATH", str(tmp_path / "obd-x-test.sqlite3"))


@pytest.fixture(autouse=True)
def api_starts_on_the_simulator(monkeypatch: pytest.MonkeyPatch) -> None:
    """The shipped service starts with no source; most API tests need a stream, so they start on the simulator."""
    from obd_predictive.server import api
    from obd_predictive.server.acquisition import SIMULATOR_DETAIL, AcquisitionService

    class SimulatorFirst(AcquisitionService):
        def __init__(self, *args, **kwargs) -> None:
            super().__init__(*args, **kwargs)
            self._activate("simulator", None, "connected", SIMULATOR_DETAIL)

    monkeypatch.setattr(api, "AcquisitionService", SimulatorFirst)
