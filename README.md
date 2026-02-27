# Modbus Slave Tool

Windows desktop Modbus Slave debugger for validating Modbus Master behavior.

## Features
- Modbus TCP + Modbus RTU slave modes
- Editable Coils / Discrete Inputs / Input Registers / Holding Registers
- Live data behavior: UI edits are reflected in subsequent master reads
- Start/Stop server from GUI
- Save/Load session config and data snapshot (`.json`)
- Request/error log panel

## Development Setup
```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e .[dev]
pytest -q
```

## Run
```bash
. .venv/bin/activate
python -m modbus_slave_tool.main
```

## Project Layout
- `src/modbus_slave_tool/model/store.py`: thread-safe Modbus data model
- `src/modbus_slave_tool/engine/tcp_server.py`: TCP slave engine
- `src/modbus_slave_tool/engine/rtu_server.py`: RTU slave engine and serial validation
- `src/modbus_slave_tool/ui/main_window.py`: desktop GUI and engine wiring
- `src/modbus_slave_tool/persistence/session.py`: JSON session save/load

## Manual Verification Checklist
1. Start app in TCP mode (`127.0.0.1:5020`, unit id 1).
2. Use a Modbus master client to read/write FC03/04/05/06/15/16.
3. Confirm writes update table values and reads return latest values.
4. Switch to RTU mode and verify serial port opens with selected settings.
5. Save session, restart app, reload session, verify values/config restored.

## Windows Packaging
From PowerShell:
```powershell
./scripts/package_windows.ps1
```
Output executable folder: `dist/ModbusSlaveTool`
