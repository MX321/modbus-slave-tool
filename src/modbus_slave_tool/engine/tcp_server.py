from __future__ import annotations

import socket
import time
import asyncio
from dataclasses import dataclass
from threading import Event, Thread
from typing import Callable

from pymodbus.datastore import (
    ModbusDeviceContext,
    ModbusSequentialDataBlock,
    ModbusServerContext,
)
from pymodbus.server import ServerStop, StartAsyncTcpServer

from modbus_slave_tool.model.store import ModbusDataStore


@dataclass(frozen=True)
class TcpServerConfig:
    host: str = "127.0.0.1"
    port: int = 5020
    unit_id: int = 1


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


class TcpSlaveEngine:
    def __init__(
        self,
        config: TcpServerConfig,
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

    def start(self) -> None:
        if self.is_running:
            return
        context = self._build_context()
        self._thread = Thread(target=self._serve, daemon=True)
        self._context = context
        self._thread.start()
        if not self._started.wait(timeout=2) or not self._wait_for_port(timeout=2.0):
            raise RuntimeError("TCP server failed to start")
        self._log(f"TCP slave started on {self._config.host}:{self._config.port}")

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
            StartAsyncTcpServer(
                self._context, address=(self._config.host, self._config.port)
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

    def _wait_for_port(self, timeout: float) -> bool:
        deadline = time.time() + timeout
        while time.time() < deadline:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(0.2)
                if sock.connect_ex((self._config.host, self._config.port)) == 0:
                    return True
            time.sleep(0.05)
        return False
