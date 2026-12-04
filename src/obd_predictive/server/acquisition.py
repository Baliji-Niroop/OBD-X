"""One acquisition loop per powertrain, fanned out to every WebSocket subscriber."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
import logging
import time
from typing import Any

from obd_predictive.acquisition.obd_adapter import OBDAdapter
from obd_predictive.acquisition.simulator_adapter import (
    FAULT_MODES,
    SimulatorAdapter,
    SimulatorFaults,
)
from obd_predictive.core.telemetry import Powertrain, TelemetryRecord

LOGGER = logging.getLogger(__name__)

SIMULATOR_DETAIL = "Built-in simulator. Values are synthetic."
OBD_INSTALL_HINT = 'Install the adapter support with: .venv\\Scripts\\python.exe -m pip install -e ".[hardware]"'
SUBSCRIBER_QUEUE_SIZE = 50
RECONNECT_MAX_DELAY_S = 10.0
PORT_SCAN_TTL_S = 5.0

BatchHandler = Callable[[list[TelemetryRecord], Powertrain], Awaitable[None]]
ObdFactory = Callable[[str | None], Any]
PortLister = Callable[[], list[dict[str, str]]]


class SourceError(Exception):
    """A requested data source could not be activated."""


def obd_support() -> tuple[bool, str | None]:
    try:
        import obd  # noqa: F401
        import serial.tools.list_ports  # noqa: F401
    except ImportError as error:
        return False, f"{error.name or 'python-OBD'} is not installed. {OBD_INSTALL_HINT}"
    return True, None


def list_serial_ports() -> list[dict[str, str]]:
    try:
        import serial.tools.list_ports as list_ports
    except ImportError:
        return []
    return [
        {"device": port.device, "description": port.description or port.device}
        for port in sorted(list_ports.comports(), key=lambda item: item.device)
    ]


class AcquisitionService:
    """Owns the active data source and reads it exactly once per powertrain."""

    def __init__(
        self,
        faults: SimulatorFaults,
        on_batch: BatchHandler,
        obd_factory: ObdFactory | None = None,
        port_lister: PortLister = list_serial_ports,
    ) -> None:
        self.faults = faults
        self.obd_factory = obd_factory
        self.port_lister = port_lister
        self.active = "none"
        self._on_batch = on_batch
        self._state = "idle"
        self._detail = "No data source selected. Complete setup to begin monitoring."
        self._selected_port: str | None = None
        self._obd: Any | None = None
        self._subscribers: dict[Powertrain, set[asyncio.Queue]] = {
            Powertrain.ICE: set(),
            Powertrain.EV: set(),
        }
        self._loops: dict[Powertrain, asyncio.Task] = {}
        self._lock = asyncio.Lock()
        self._ports_cache: tuple[float, list[dict[str, str]]] | None = None

    async def _scan_ports(self, refresh: bool) -> list[dict[str, str]]:
        cached = self._ports_cache
        if not refresh and cached is not None and time.monotonic() - cached[0] < PORT_SCAN_TTL_S:
            return cached[1]
        ports = await asyncio.to_thread(self.port_lister)
        self._ports_cache = (time.monotonic(), ports)
        return ports

    async def subscribe(self, powertrain: Powertrain) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue(maxsize=SUBSCRIBER_QUEUE_SIZE)
        async with self._lock:
            self._subscribers[powertrain].add(queue)
            self._start_loop(powertrain)
        return queue

    async def unsubscribe(self, powertrain: Powertrain, queue: asyncio.Queue) -> None:
        async with self._lock:
            self._subscribers[powertrain].discard(queue)
            if not self._subscribers[powertrain]:
                await self._stop_loops([powertrain])

    async def shutdown(self) -> None:
        async with self._lock:
            await self._stop_loops(list(self._loops))
            await self._release_obd()

    async def status(self, refresh_ports: bool = False) -> dict[str, Any]:
        available, reason = self._obd_available()
        ports: list[dict[str, str]] = []
        if available:
            try:
                ports = await self._scan_ports(refresh_ports)
            except Exception as error:
                LOGGER.warning("Serial port discovery failed: %s", error)
        detail = self._detail
        if self.active == "obd" and self._subscribers[Powertrain.EV]:
            detail = "OBD-II adapters do not support electric vehicles; the EV view receives no data."
        return {
            "active": self.active,
            "state": self._state,
            "detail": detail,
            "obd": {
                "available": available,
                "reason": reason,
                "ports": ports,
                "selected_port": self._selected_port,
            },
            "fault_mode": self.faults.mode,
            "fault_modes": list(FAULT_MODES),
        }

    async def switch(self, source: str, port: str | None = None) -> None:
        async with self._lock:
            if source == "none":
                await self._stop_loops(list(self._loops))
                await self._release_obd()
                self._activate("none", None, "idle", "No data source selected. Complete setup to begin monitoring.")
                return
            if source == "simulator":
                await self._stop_loops(list(self._loops))
                await self._release_obd()
                self._activate("simulator", None, "connected", SIMULATOR_DETAIL)
                self._restart_loops()
                return
            if source != "obd":
                raise SourceError(f"Unknown source: {source}")
            await self._switch_to_obd(port)

    async def _switch_to_obd(self, port: str | None) -> None:
        available, reason = self._obd_available()
        if not available:
            raise SourceError(reason or "OBD-II support is not available.")

        previous_state, previous_detail = self._state, self._detail
        previous_obd, previous_port = self._obd, self._selected_port
        self._state, self._detail = "connecting", "Connecting to the OBD-II adapter."
        if self.active == "obd":
            await self._stop_loops(list(self._loops))
            await self._release_obd()

        adapter = self._create_obd(port)
        try:
            await adapter.connect()
        except Exception as error:
            await self._discard(adapter)
            message = f"Could not connect to the OBD-II adapter: {error}"
            if previous_obd is not None:
                await self._restore_obd(previous_obd, previous_port, message)
            else:
                self._state, self._detail = previous_state, previous_detail
            raise SourceError(message) from error

        await self._stop_loops(list(self._loops))
        self._obd = adapter
        self._activate("obd", port, "connected", self._obd_detail(adapter))
        self._restart_loops()

    async def _restore_obd(self, adapter: Any, port: str | None, message: str) -> None:
        try:
            await adapter.connect()
        except Exception as error:
            LOGGER.error("Previous OBD-II connection could not be restored: %s", error)
            await self._discard(adapter)
            self._activate("simulator", None, "connected", SIMULATOR_DETAIL)
            self._restart_loops()
            raise SourceError(
                f"{message} The previous OBD-II connection could not be restored, so the simulator is active."
            ) from error
        self._obd = adapter
        self._activate("obd", port, "connected", self._obd_detail(adapter))
        self._restart_loops()

    def _activate(self, source: str, port: str | None, state: str, detail: str) -> None:
        self.active = source
        self._selected_port = port
        self._state = state
        self._detail = detail

    def _create_obd(self, port: str | None) -> Any:
        if self.obd_factory is not None:
            return self.obd_factory(port)
        return OBDAdapter(port=port)

    def _obd_available(self) -> tuple[bool, str | None]:
        if self.obd_factory is not None:
            return True, None
        return obd_support()

    @staticmethod
    def _obd_detail(adapter: Any) -> str:
        name = getattr(adapter, "adapter_name", None) or "auto-detected port"
        protocol = getattr(adapter, "protocol", None) or "unknown protocol"
        return f"OBD-II adapter on {name}, {protocol}."

    async def _release_obd(self) -> None:
        adapter, self._obd = self._obd, None
        if adapter is not None:
            await self._discard(adapter)

    @staticmethod
    async def _discard(adapter: Any) -> None:
        try:
            await adapter.disconnect()
        except Exception as error:
            LOGGER.warning("OBD-II adapter did not close cleanly: %s", error)

    def _restart_loops(self) -> None:
        for powertrain, queues in self._subscribers.items():
            if queues:
                self._start_loop(powertrain)

    def _start_loop(self, powertrain: Powertrain) -> None:
        if powertrain in self._loops:
            return
        if self.active == "none":
            return
        if self.active == "simulator":
            coroutine = self._run_simulator(powertrain)
        elif powertrain == Powertrain.ICE:
            coroutine = self._run_obd()
        else:
            return
        task = asyncio.create_task(coroutine)
        task.add_done_callback(self._log_task_end)
        self._loops[powertrain] = task

    async def _stop_loops(self, powertrains: list[Powertrain]) -> None:
        tasks = [task for key in powertrains if (task := self._loops.pop(key, None)) is not None]
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    @staticmethod
    def _log_task_end(task: asyncio.Task) -> None:
        if not task.cancelled() and task.exception() is not None:
            LOGGER.error("Acquisition loop stopped", exc_info=task.exception())

    async def _run_simulator(self, powertrain: Powertrain) -> None:
        adapter = SimulatorAdapter(powertrain, self.faults)
        await adapter.connect()
        stream = adapter.stream()
        try:
            async for batch in stream:
                await self._publish(powertrain, batch)
        finally:
            await stream.aclose()
            await adapter.disconnect()

    async def _run_obd(self) -> None:
        adapter = self._obd
        if adapter is None:
            return
        delay = 1.0
        while True:
            try:
                if not adapter.connected:
                    self._state, self._detail = "connecting", "Reconnecting to the OBD-II adapter."
                    await adapter.connect()
                self._state, self._detail = "connected", self._obd_detail(adapter)
                delay = 1.0
                async for batch in adapter.stream():
                    await self._publish(Powertrain.ICE, batch)
                return
            except asyncio.CancelledError:
                raise
            except Exception as error:
                LOGGER.error("OBD-II acquisition error: %s", error)
                self._state, self._detail = "error", f"OBD-II adapter error: {error}"
                await asyncio.sleep(delay)
                delay = min(delay * 2, RECONNECT_MAX_DELAY_S)

    async def _publish(self, powertrain: Powertrain, batch: list[TelemetryRecord]) -> None:
        try:
            await self._on_batch(batch, powertrain)
        except Exception:
            LOGGER.exception("Could not persist a telemetry batch")
        for queue in list(self._subscribers[powertrain]):
            if queue.full():
                queue.get_nowait()
            queue.put_nowait(batch)
