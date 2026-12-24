import asyncio
import time

from obd_predictive.acquisition.simulator_adapter import RPM_PER_KPH, SimulatorAdapter, SimulatorFaults, _ice_values
from obd_predictive.core.telemetry import Powertrain


def _first_batch(adapter: SimulatorAdapter) -> dict[str, float]:
    async def run() -> dict[str, float]:
        await adapter.connect()
        try:
            batch = await adapter.stream().__anext__()
        finally:
            await adapter.disconnect()
        return {record.parameter_id: record.value for record in batch}

    return asyncio.run(run())


def test_restarted_stream_continues_the_waveform() -> None:
    faults = SimulatorFaults()
    faults.started_at = time.monotonic() - 40

    values = _first_batch(SimulatorAdapter(Powertrain.ICE, faults))

    expected = _ice_values(40, "normal", 0.0)
    assert abs(values["coolant_c"] - expected["coolant_c"][0]) < 0.1
    assert values["coolant_c"] != _ice_values(0, "normal", 0.0)["coolant_c"][0]


def test_two_adapters_share_one_clock() -> None:
    faults = SimulatorFaults()
    faults.started_at = time.monotonic() - 25

    first = _first_batch(SimulatorAdapter(Powertrain.ICE, faults))
    second = _first_batch(SimulatorAdapter(Powertrain.ICE, faults))

    assert abs(first["rpm"] - second["rpm"]) < 20


def test_engine_speed_follows_road_speed_and_never_drops_below_idle() -> None:
    for index in range(300):
        values = _ice_values(index, "normal", 0.0)
        speed, rpm = values["speed_kph"][0], values["rpm"][0]
        assert abs(rpm / speed - RPM_PER_KPH) < 1e-9
        assert rpm > 1000

