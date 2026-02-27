import pytest

from modbus_slave_tool.model.store import ModbusDataStore


def test_holding_register_read_write_roundtrip():
    store = ModbusDataStore(size=16)
    store.write_holding_registers(2, [10, 20, 30])
    assert store.read_holding_registers(2, 3) == [10, 20, 30]


def test_coil_values_must_be_binary():
    store = ModbusDataStore(size=8)
    with pytest.raises(ValueError):
        store.write_coils(0, [0, 1, 2])


def test_out_of_bounds_access_raises_index_error():
    store = ModbusDataStore(size=8)
    with pytest.raises(IndexError):
        store.read_input_registers(7, 2)


def test_discrete_inputs_can_be_bulk_updated():
    store = ModbusDataStore(size=8)
    store.write_discrete_inputs(1, [1, 0, 1])
    assert store.read_discrete_inputs(0, 5) == [0, 1, 0, 1, 0]
