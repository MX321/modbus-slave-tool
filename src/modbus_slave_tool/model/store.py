from __future__ import annotations

from dataclasses import dataclass, field
from threading import RLock
from typing import Iterable, List


@dataclass
class ModbusDataStore:
    size: int = 1000
    _coils: list[int] = field(init=False, repr=False)
    _discrete_inputs: list[int] = field(init=False, repr=False)
    _input_registers: list[int] = field(init=False, repr=False)
    _holding_registers: list[int] = field(init=False, repr=False)
    _lock: RLock = field(default_factory=RLock, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.size <= 0:
            raise ValueError("size must be > 0")
        self._coils = [0] * self.size
        self._discrete_inputs = [0] * self.size
        self._input_registers = [0] * self.size
        self._holding_registers = [0] * self.size

    def read_coils(self, address: int, count: int) -> list[int]:
        return self._read(self._coils, address, count)

    def write_coils(self, address: int, values: Iterable[int]) -> None:
        self._write_bits(self._coils, address, values)

    def read_discrete_inputs(self, address: int, count: int) -> list[int]:
        return self._read(self._discrete_inputs, address, count)

    def write_discrete_inputs(self, address: int, values: Iterable[int]) -> None:
        self._write_bits(self._discrete_inputs, address, values)

    def read_input_registers(self, address: int, count: int) -> list[int]:
        return self._read(self._input_registers, address, count)

    def write_input_registers(self, address: int, values: Iterable[int]) -> None:
        self._write_registers(self._input_registers, address, values)

    def read_holding_registers(self, address: int, count: int) -> list[int]:
        return self._read(self._holding_registers, address, count)

    def write_holding_registers(self, address: int, values: Iterable[int]) -> None:
        self._write_registers(self._holding_registers, address, values)

    def snapshot(self) -> dict[str, list[int]]:
        with self._lock:
            return {
                "coils": self._coils.copy(),
                "discrete_inputs": self._discrete_inputs.copy(),
                "input_registers": self._input_registers.copy(),
                "holding_registers": self._holding_registers.copy(),
            }

    def load_snapshot(self, payload: dict[str, list[int]]) -> None:
        def _block(name: str) -> list[int]:
            values = list(payload.get(name, []))
            if len(values) < self.size:
                values.extend([0] * (self.size - len(values)))
            return values[: self.size]

        with self._lock:
            self._coils = _block("coils")
            self._discrete_inputs = _block("discrete_inputs")
            self._input_registers = _block("input_registers")
            self._holding_registers = _block("holding_registers")

    def _read(self, block: list[int], address: int, count: int) -> list[int]:
        self._validate_bounds(address, count)
        with self._lock:
            return block[address : address + count]

    def _write_bits(self, block: list[int], address: int, values: Iterable[int]) -> None:
        data = list(values)
        for v in data:
            if v not in (0, 1):
                raise ValueError("bit values must be 0 or 1")
        self._write(block, address, data)

    def _write_registers(self, block: list[int], address: int, values: Iterable[int]) -> None:
        data = list(values)
        for v in data:
            if v < 0 or v > 0xFFFF:
                raise ValueError("register values must be 0..65535")
        self._write(block, address, data)

    def _write(self, block: list[int], address: int, data: List[int]) -> None:
        self._validate_bounds(address, len(data))
        with self._lock:
            block[address : address + len(data)] = data

    def _validate_bounds(self, address: int, count: int) -> None:
        if address < 0 or count < 0:
            raise IndexError("address/count must be >= 0")
        if address + count > self.size:
            raise IndexError("address range out of bounds")
