from modbus_slave_tool.model.store import ModbusDataStore
from modbus_slave_tool.ui.main_window import MainWindow


def test_main_window_has_protocol_selector_and_controls(qtbot):
    window = MainWindow(ModbusDataStore(size=32))
    qtbot.addWidget(window)

    assert window.protocol_selector.count() == 2
    assert window.protocol_selector.itemText(0) == "TCP"
    assert window.protocol_selector.itemText(1) == "RTU"
    assert window.start_button.text() == "Start"
    assert window.stop_button.text() == "Stop"
    assert "Stopped" in window.status_value.text()


def test_running_state_locks_config_controls(qtbot):
    window = MainWindow(ModbusDataStore(size=32))
    qtbot.addWidget(window)

    window._set_running_state(True)
    assert not window.protocol_selector.isEnabled()
    assert not window.protocol_stack.isEnabled()
    assert "Running" in window.status_value.text()

    window._set_running_state(False)
    assert window.protocol_selector.isEnabled()
    assert window.protocol_stack.isEnabled()
    assert "Stopped" in window.status_value.text()


def test_protocol_switch_only_shows_selected_config_panel(qtbot):
    window = MainWindow(ModbusDataStore(size=32))
    qtbot.addWidget(window)
    window.show()

    window.protocol_selector.setCurrentText("TCP")
    assert window.protocol_stack.currentIndex() == 0

    window.protocol_selector.setCurrentText("RTU")
    assert window.protocol_stack.currentIndex() == 1


def test_refresh_com_ports_populates_dropdown(qtbot, monkeypatch):
    class _Port:
        def __init__(self, device, description):
            self.device = device
            self.description = description

    monkeypatch.setattr(
        "modbus_slave_tool.ui.main_window.list_serial_ports",
        lambda: [_Port("COM3", "USB Serial Device"), _Port("COM7", "Bluetooth Link")],
    )

    window = MainWindow(ModbusDataStore(size=32))
    qtbot.addWidget(window)
    window.refresh_com_ports()

    assert window.serial_port_combo.count() == 2
    assert window.serial_port_combo.itemText(0) == "COM3 - USB Serial Device"
