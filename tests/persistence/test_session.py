from pathlib import Path

from modbus_slave_tool.model.store import ModbusDataStore
from modbus_slave_tool.persistence.session import SessionConfig, load_session, save_session


def test_session_save_load_roundtrip(tmp_path: Path):
    store = ModbusDataStore(size=16)
    store.write_holding_registers(1, [12, 34])
    store.write_coils(2, [1, 0, 1])

    cfg = SessionConfig(
        protocol="TCP",
        tcp_host="127.0.0.1",
        tcp_port=1502,
        unit_id=1,
        serial_port="COM3",
        baudrate=19200,
        bytesize=8,
        parity="N",
        stopbits=1,
    )

    target = tmp_path / "session.json"
    save_session(target, cfg, store)

    loaded_cfg, loaded_store = load_session(target)

    assert loaded_cfg.protocol == "TCP"
    assert loaded_cfg.tcp_port == 1502
    assert loaded_store.read_holding_registers(1, 2) == [12, 34]
    assert loaded_store.read_coils(2, 3) == [1, 0, 1]
