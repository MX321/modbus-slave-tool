from __future__ import annotations

import asyncio
from dataclasses import dataclass
from threading import Event, Thread
from typing import Callable

from pymodbus.datastore import (
    ModbusDeviceContext,
    ModbusSequentialDataBlock,
    ModbusServerContext,
)
from pymodbus.server import ServerStop, StartAsyncSerialServer

from modbus_slave_tool.model.store import ModbusDataStore


@dataclass(frozen=True)
class RtuServerConfig:
    port: str
    baudrate: int = 9600
    bytesize: int = 8
    parity: str = "N"
    stopbits: int = 1
    unit_id: int = 1

    def __post_init__(self) -> None:
        if self.bytesize not in (5, 6, 7, 8):
            raise ValueError("bytesize must be one of 5,6,7,8")
        if self.stopbits not in (1, 2):
            raise ValueError("stopbits must be 1 or 2")
        if self.normalized_parity not in ("N", "E", "O"):
            raise ValueError("parity must be one of N,E,O")
        if self.baudrate <= 0:
            raise ValueError("baudrate must be positive")

    @property
    def normalized_parity(self) -> str:
        return self.parity.upper()


class RtuBackendUnavailableError(RuntimeError):
    pass


class _StoreBackedBlock(ModbusSequentialDataBlock):
    def __init__(self, store: ModbusDataStore, block: str):
        super().__init__(0, [0] * store.size)
        self._store = store
        self._block = block

    def getValues(self, address, count=1):  # noqa: N802
        if self._block == "co":
            return self._store.read_coils(address, count)
        if self._block == "di":
            return self._store.read_discrete_inputs(address, count)
        if self._block == "ir":
            return self._store.read_input_registers(address, count)
        return self._store.read_holding_registers(address, count)

    def setValues(self, address, values):  # noqa: N802
        values = list(values)
        if self._block == "co":
            self._store.write_coils(address, values)
        elif self._block == "di":
            self._store.write_discrete_inputs(address, values)
        elif self._block == "ir":
            self._store.write_input_registers(address, values)
        else:
            self._store.write_holding_registers(address, values)


class RtuSlaveEngine:
    def __init__(
        self,
        config: RtuServerConfig,
        store: ModbusDataStore,
        log_callback: Callable[[str], None] | None = None,
    ) -> None:
        self._config = config
        self._store = store
        self._log = log_callback or (lambda _msg: None)
        self._context: ModbusServerContext | None = None
        self._thread: Thread | None = None
        self._started = Event()

    @property
    def is_running(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    def validate_backend(self) -> None:
        try:
            import serial  # type: ignore # noqa: F401
        except ImportError as exc:  # pragma: no cover - depends on local env
            raise RtuBackendUnavailableError(
                "pyserial is required for Modbus RTU server"
            ) from exc

    def start(self) -> None:
        if self.is_running:
            return
        self.validate_backend()
        self._context = self._build_context()
        self._thread = Thread(target=self._serve, daemon=True)
        self._thread.start()
        if not self._started.wait(timeout=2):
            raise RuntimeError("RTU server failed to start")
        self._log(f"RTU slave started on {self._config.port}")

    def stop(self) -> None:
        if not self.is_running:
            return
        ServerStop()
        if self._thread:
            self._thread.join(timeout=2)
        self._thread = None
        self._started.clear()

    def _serve(self) -> None:
        assert self._context is not None
        self._started.set()
        asyncio.run(
            StartAsyncSerialServer(
                context=self._context,
                port=self._config.port,
                baudrate=self._config.baudrate,
                bytesize=self._config.bytesize,
                parity=self._config.normalized_parity,
                stopbits=self._config.stopbits,
            )
        )

    def _build_context(self) -> ModbusServerContext:
        device = ModbusDeviceContext(
            co=_StoreBackedBlock(self._store, "co"),
            di=_StoreBackedBlock(self._store, "di"),
            ir=_StoreBackedBlock(self._store, "ir"),
            hr=_StoreBackedBlock(self._store, "hr"),
        )
        return ModbusServerContext(devices={self._config.unit_id: device}, single=False)
