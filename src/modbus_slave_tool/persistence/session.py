from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from modbus_slave_tool.model.store import ModbusDataStore


@dataclass(frozen=True)
class SessionConfig:
    protocol: str = "TCP"
    tcp_host: str = "127.0.0.1"
    tcp_port: int = 5020
    unit_id: int = 1
    serial_port: str = "COM1"
    baudrate: int = 9600
    bytesize: int = 8
    parity: str = "N"
    stopbits: int = 1


def save_session(path: Path, cfg: SessionConfig, store: ModbusDataStore) -> None:
    payload = {
        "config": asdict(cfg),
        "store_size": store.size,
        "data": store.snapshot(),
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def load_session(path: Path) -> tuple[SessionConfig, ModbusDataStore]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    cfg = SessionConfig(**payload["config"])
    store = ModbusDataStore(size=int(payload.get("store_size", 1000)))
    store.load_snapshot(payload.get("data", {}))
    return cfg, store
