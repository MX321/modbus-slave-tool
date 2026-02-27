from __future__ import annotations

from PySide6.QtWidgets import QApplication

from modbus_slave_tool.model.store import ModbusDataStore
from modbus_slave_tool.ui.main_window import MainWindow


def build_app() -> QApplication:
    return QApplication.instance() or QApplication([])


def create_main_window() -> MainWindow:
    return MainWindow(ModbusDataStore(size=1000))
