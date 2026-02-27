import socket
import time

from pymodbus.client import ModbusTcpClient

from modbus_slave_tool.engine.tcp_server import TcpSlaveEngine, TcpServerConfig
from modbus_slave_tool.model.store import ModbusDataStore


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def test_tcp_engine_start_stop_lifecycle():
    store = ModbusDataStore(size=32)
    cfg = TcpServerConfig(host="127.0.0.1", port=_free_port(), unit_id=1)
    engine = TcpSlaveEngine(cfg, store)

    engine.start()
    assert engine.is_running

    engine.stop()
    assert not engine.is_running


def test_tcp_engine_master_write_then_read_roundtrip():
    store = ModbusDataStore(size=32)
    port = _free_port()
    cfg = TcpServerConfig(host="127.0.0.1", port=port, unit_id=1)
    engine = TcpSlaveEngine(cfg, store)
    engine.start()

    client = ModbusTcpClient("127.0.0.1", port=port, timeout=2)
    assert client.connect()

    wr = client.write_register(3, 1234, device_id=1)
    assert not wr.isError()

    # allow server thread to apply write
    time.sleep(0.1)

    rr = client.read_holding_registers(3, count=1, device_id=1)
    assert not rr.isError()
    assert rr.registers == [1234]

    client.close()
    engine.stop()
