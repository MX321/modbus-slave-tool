from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QPlainTextEdit,
    QSpinBox,
    QStackedWidget,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from serial.tools.list_ports import comports

from modbus_slave_tool.engine.rtu_server import (
    RtuBackendUnavailableError,
    RtuServerConfig,
    RtuSlaveEngine,
)
from modbus_slave_tool.engine.tcp_server import TcpServerConfig, TcpSlaveEngine
from modbus_slave_tool.model.store import ModbusDataStore
from modbus_slave_tool.persistence.session import SessionConfig, load_session, save_session


def list_serial_ports():
    return list(comports())


class DataTableWidget(QTableWidget):
    def __init__(self, size: int, write_cell):
        super().__init__(size, 2)
        self._size = size
        self._write_cell = write_cell
        self.setHorizontalHeaderLabels(["Address", "Value"])
        for row in range(size):
            addr_item = QTableWidgetItem(str(row))
            addr_item.setFlags(addr_item.flags() & ~Qt.ItemIsEditable)
            self.setItem(row, 0, addr_item)
            self.setItem(row, 1, QTableWidgetItem("0"))
        self.cellChanged.connect(self._on_cell_changed)
        self.resizeColumnsToContents()

    def refresh_values(self, values: list[int]) -> None:
        self.blockSignals(True)
        for row in range(min(self._size, len(values))):
            self.item(row, 1).setText(str(values[row]))
        self.blockSignals(False)

    def _on_cell_changed(self, row: int, column: int) -> None:
        if column != 1:
            return
        item = self.item(row, column)
        if item is None:
            return
        text = item.text().strip()
        try:
            value = int(text)
            self._write_cell(row, value)
        except ValueError:
            item.setText("0")


class MainWindow(QMainWindow):
    def __init__(self, store: ModbusDataStore):
        super().__init__()
        self.store = store
        self._engine = None
        self.setWindowTitle("Modbus Slave Debug Tool")
        self.resize(1160, 760)

        self.protocol_selector = QComboBox()
        self.protocol_selector.addItems(["TCP", "RTU"])

        self.start_button = QPushButton("Start")
        self.stop_button = QPushButton("Stop")
        self.stop_button.setEnabled(False)
        self.save_button = QPushButton("Save Session")
        self.load_button = QPushButton("Load Session")
        self.status_value = QLabel("● Stopped")
        self.status_value.setObjectName("StatusStopped")

        self.unit_id_spin = QSpinBox()
        self.unit_id_spin.setRange(1, 247)
        self.unit_id_spin.setValue(1)

        self.tcp_host_edit = QLineEdit("127.0.0.1")
        self.tcp_port_spin = QSpinBox()
        self.tcp_port_spin.setRange(1, 65535)
        self.tcp_port_spin.setValue(5020)

        self.serial_port_combo = QComboBox()
        self.refresh_ports_button = QPushButton("Refresh COM")
        self.baudrate_combo = QComboBox()
        self.baudrate_combo.addItems(["9600", "19200", "38400", "57600", "115200"])
        self.baudrate_combo.setCurrentText("9600")
        self.bytesize_combo = QComboBox()
        self.bytesize_combo.addItems(["5", "6", "7", "8"])
        self.bytesize_combo.setCurrentText("8")
        self.parity_selector = QComboBox()
        self.parity_selector.addItems(["N", "E", "O"])
        self.stopbits_combo = QComboBox()
        self.stopbits_combo.addItems(["1", "2"])
        self.stopbits_combo.setCurrentText("1")

        controls = QHBoxLayout()
        controls.addWidget(QLabel("Protocol"))
        controls.addWidget(self.protocol_selector)
        controls.addWidget(QLabel("Unit ID"))
        controls.addWidget(self.unit_id_spin)
        controls.addWidget(self.start_button)
        controls.addWidget(self.stop_button)
        controls.addWidget(self.save_button)
        controls.addWidget(self.load_button)
        controls.addWidget(QLabel("Status"))
        controls.addWidget(self.status_value)
        controls.addStretch(1)

        self.protocol_stack = QStackedWidget()
        self.protocol_stack.addWidget(self._build_tcp_panel())
        self.protocol_stack.addWidget(self._build_rtu_panel())

        self.coils_table = DataTableWidget(self.store.size, self._write_coil)
        self.discrete_table = DataTableWidget(self.store.size, self._write_discrete)
        self.inputs_table = DataTableWidget(self.store.size, self._write_input_register)
        self.holdings_table = DataTableWidget(self.store.size, self._write_holding_register)

        self.tabs = QTabWidget()
        self.tabs.addTab(self.coils_table, "Coils")
        self.tabs.addTab(self.discrete_table, "Discrete Inputs")
        self.tabs.addTab(self.inputs_table, "Input Registers")
        self.tabs.addTab(self.holdings_table, "Holding Registers")

        self.log_box = QPlainTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setPlaceholderText("Request and error logs...")

        root = QVBoxLayout()
        root.addLayout(controls)
        root.addWidget(self.protocol_stack)
        root.addWidget(self.tabs, 3)
        root.addWidget(QLabel("Logs"))
        root.addWidget(self.log_box, 1)

        container = QWidget()
        container.setLayout(root)
        self.setCentralWidget(container)

        self.protocol_selector.currentTextChanged.connect(self._on_protocol_changed)
        self.refresh_ports_button.clicked.connect(self.refresh_com_ports)
        self.start_button.clicked.connect(self._start_server)
        self.stop_button.clicked.connect(self._stop_server)
        self.save_button.clicked.connect(self._save_session)
        self.load_button.clicked.connect(self._load_session)

        self.refresh_com_ports()
        self._on_protocol_changed(self.protocol_selector.currentText())
        self.refresh_tables()
        self._apply_modern_style()

    def _build_tcp_panel(self) -> QWidget:
        panel = QFrame()
        panel.setObjectName("ConfigCard")
        layout = QFormLayout(panel)
        layout.addRow("TCP Host", self.tcp_host_edit)
        layout.addRow("TCP Port", self.tcp_port_spin)
        return panel

    def _build_rtu_panel(self) -> QWidget:
        panel = QFrame()
        panel.setObjectName("ConfigCard")
        layout = QFormLayout(panel)

        port_row = QHBoxLayout()
        port_row.addWidget(self.serial_port_combo, 1)
        port_row.addWidget(self.refresh_ports_button)
        port_widget = QWidget()
        port_widget.setLayout(port_row)

        layout.addRow("COM Port", port_widget)
        layout.addRow("Baudrate", self.baudrate_combo)
        layout.addRow("Data Bits", self.bytesize_combo)
        layout.addRow("Parity", self.parity_selector)
        layout.addRow("Stop Bits", self.stopbits_combo)
        return panel

    def _apply_modern_style(self) -> None:
        self.setStyleSheet(
            """
            QMainWindow { background: #f4f7fb; }
            QLabel { color: #2a3441; font-size: 13px; }
            QLabel#StatusStopped { color: #8a2c2c; font-weight: 700; }
            QLabel#StatusRunning { color: #157a3d; font-weight: 700; }
            QFrame#ConfigCard {
                background: #ffffff;
                border: 1px solid #dde6f0;
                border-radius: 12px;
                padding: 10px;
            }
            QComboBox, QLineEdit, QSpinBox, QPlainTextEdit, QTableWidget {
                background: #ffffff;
                border: 1px solid #c8d6e5;
                border-radius: 8px;
                padding: 4px 8px;
                selection-background-color: #2f80ed;
            }
            QPushButton {
                background: #2f80ed;
                color: white;
                border: 0;
                border-radius: 8px;
                padding: 6px 12px;
                font-weight: 600;
            }
            QPushButton:disabled { background: #9cbde8; }
            QTabWidget::pane {
                border: 1px solid #d5e0eb;
                border-radius: 10px;
                background: #ffffff;
            }
            QTabBar::tab {
                background: #e9f0fa;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                padding: 8px 12px;
                margin-right: 4px;
            }
            QTabBar::tab:selected { background: #2f80ed; color: #ffffff; }
            """
        )

    def append_log(self, message: str) -> None:
        self.log_box.appendPlainText(message)

    def refresh_com_ports(self) -> None:
        previous_device = self.serial_port_combo.currentData()
        self.serial_port_combo.clear()
        ports = list_serial_ports()
        if not ports:
            self.serial_port_combo.addItem("No COM ports detected", "COM1")
            return
        for p in ports:
            text = f"{p.device} - {p.description}" if p.description else p.device
            self.serial_port_combo.addItem(text, p.device)

        if previous_device:
            idx = self.serial_port_combo.findData(previous_device)
            if idx >= 0:
                self.serial_port_combo.setCurrentIndex(idx)

    def refresh_tables(self) -> None:
        self.coils_table.refresh_values(self.store.read_coils(0, self.store.size))
        self.discrete_table.refresh_values(self.store.read_discrete_inputs(0, self.store.size))
        self.inputs_table.refresh_values(self.store.read_input_registers(0, self.store.size))
        self.holdings_table.refresh_values(self.store.read_holding_registers(0, self.store.size))

    def _on_protocol_changed(self, protocol: str) -> None:
        self.protocol_stack.setCurrentIndex(0 if protocol == "TCP" else 1)

    def _start_server(self) -> None:
        try:
            if self.protocol_selector.currentText() == "TCP":
                cfg = TcpServerConfig(
                    host=self.tcp_host_edit.text().strip() or "127.0.0.1",
                    port=self.tcp_port_spin.value(),
                    unit_id=self.unit_id_spin.value(),
                )
                self._engine = TcpSlaveEngine(cfg, self.store, self.append_log)
            else:
                cfg = RtuServerConfig(
                    port=self.serial_port_combo.currentData() or "COM1",
                    baudrate=int(self.baudrate_combo.currentText()),
                    bytesize=int(self.bytesize_combo.currentText()),
                    parity=self.parity_selector.currentText(),
                    stopbits=int(self.stopbits_combo.currentText()),
                    unit_id=self.unit_id_spin.value(),
                )
                self._engine = RtuSlaveEngine(cfg, self.store, self.append_log)
            self._engine.start()
        except (ValueError, RuntimeError, RtuBackendUnavailableError) as exc:
            QMessageBox.critical(self, "Start Failed", str(exc))
            return

        self._set_running_state(True)
        self.append_log("Server started")

    def _stop_server(self) -> None:
        if self._engine:
            self._engine.stop()
            self._engine = None
        self._set_running_state(False)
        self.append_log("Server stopped")

    def _set_running_state(self, is_running: bool) -> None:
        self.start_button.setEnabled(not is_running)
        self.stop_button.setEnabled(is_running)
        self.protocol_selector.setEnabled(not is_running)
        self.protocol_stack.setEnabled(not is_running)
        self.unit_id_spin.setEnabled(not is_running)
        self.save_button.setEnabled(not is_running)
        self.load_button.setEnabled(not is_running)
        if is_running:
            self.status_value.setText("● Running")
            self.status_value.setObjectName("StatusRunning")
        else:
            self.status_value.setText("● Stopped")
            self.status_value.setObjectName("StatusStopped")
        self.status_value.style().unpolish(self.status_value)
        self.status_value.style().polish(self.status_value)

    def _build_session_config(self) -> SessionConfig:
        return SessionConfig(
            protocol=self.protocol_selector.currentText(),
            tcp_host=self.tcp_host_edit.text().strip() or "127.0.0.1",
            tcp_port=self.tcp_port_spin.value(),
            unit_id=self.unit_id_spin.value(),
            serial_port=self.serial_port_combo.currentData() or "COM1",
            baudrate=int(self.baudrate_combo.currentText()),
            bytesize=int(self.bytesize_combo.currentText()),
            parity=self.parity_selector.currentText(),
            stopbits=int(self.stopbits_combo.currentText()),
        )

    def _save_session(self) -> None:
        target, _ = QFileDialog.getSaveFileName(
            self, "Save Session", str(Path.cwd() / "session.json"), "JSON (*.json)"
        )
        if not target:
            return
        save_session(Path(target), self._build_session_config(), self.store)
        self.append_log(f"Session saved: {target}")

    def _load_session(self) -> None:
        source, _ = QFileDialog.getOpenFileName(
            self, "Load Session", str(Path.cwd()), "JSON (*.json)"
        )
        if not source:
            return
        cfg, store = load_session(Path(source))
        self.store = store
        self.protocol_selector.setCurrentText(cfg.protocol)
        self.tcp_host_edit.setText(cfg.tcp_host)
        self.tcp_port_spin.setValue(cfg.tcp_port)
        self.unit_id_spin.setValue(cfg.unit_id)

        idx = self.serial_port_combo.findData(cfg.serial_port)
        if idx < 0:
            self.serial_port_combo.addItem(cfg.serial_port, cfg.serial_port)
            idx = self.serial_port_combo.findData(cfg.serial_port)
        self.serial_port_combo.setCurrentIndex(max(0, idx))

        self.baudrate_combo.setCurrentText(str(cfg.baudrate))
        self.bytesize_combo.setCurrentText(str(cfg.bytesize))
        self.parity_selector.setCurrentText(cfg.parity)
        self.stopbits_combo.setCurrentText(str(cfg.stopbits))
        self.refresh_tables()
        self.append_log(f"Session loaded: {source}")

    def _write_coil(self, address: int, value: int) -> None:
        self.store.write_coils(address, [1 if value else 0])

    def _write_discrete(self, address: int, value: int) -> None:
        self.store.write_discrete_inputs(address, [1 if value else 0])

    def _write_input_register(self, address: int, value: int) -> None:
        self.store.write_input_registers(address, [value])

    def _write_holding_register(self, address: int, value: int) -> None:
        self.store.write_holding_registers(address, [value])
