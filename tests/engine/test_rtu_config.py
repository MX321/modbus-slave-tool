import pytest

from modbus_slave_tool.engine.rtu_server import RtuServerConfig


def test_rtu_config_accepts_valid_serial_settings():
    cfg = RtuServerConfig(port="COM3", baudrate=19200, bytesize=8, parity="N", stopbits=1)
    assert cfg.normalized_parity == "N"


def test_rtu_config_rejects_invalid_parity():
    with pytest.raises(ValueError):
        RtuServerConfig(port="COM4", parity="X")


def test_rtu_config_rejects_invalid_bytesize():
    with pytest.raises(ValueError):
        RtuServerConfig(port="COM4", bytesize=9)
