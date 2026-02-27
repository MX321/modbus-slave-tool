# Modbus Slave Debugger Design

## Goal
Build a Windows desktop Modbus Slave debugging tool to simulate RTU/TCP slave behavior for validating Modbus Master implementations.

## Scope (V1)
- Protocols: Modbus RTU + Modbus TCP
- Desktop UI: Python + PySide6
- Editable data blocks: Coils, Discrete Inputs, Input Registers, Holding Registers
- Live behavior: UI edits immediately reflected in next master read
- Write support: FC05/06/15/16 updates local data model
- Logging: request/error logs with timestamps; clear/export
- Persistence: save/load session as JSON

## Architecture
- Single process with two runtime domains:
  - GUI thread (PySide6)
  - background worker thread running Modbus server engine
- Core modules:
  - `src/modbus_slave_tool/ui/` for GUI widgets and user interactions
  - `src/modbus_slave_tool/engine/` for protocol server lifecycle and request handling
  - `src/modbus_slave_tool/model/` for in-memory register/coils data model
  - `src/modbus_slave_tool/persistence/` for JSON config snapshot

## Data Flow
1. User configures RTU/TCP settings in UI.
2. UI starts engine worker.
3. Engine serves Modbus requests and reads/writes shared data model.
4. UI edits directly update model through thread-safe API.
5. Engine emits structured request log events to UI.

## Error Handling
- Invalid address/value returns Modbus exception response.
- Startup failures (port occupied, serial unavailable) surfaced to status bar and logs.
- Stop/start lifecycle ensures socket/serial cleanup before restart.

## Testing Strategy
- TDD for model and engine logic.
- Unit tests:
  - address bounds/typing for all four data blocks
  - FC write path updates model correctly
- Integration tests:
  - local TCP slave start
  - simulated master reads/writes for FC01/02/03/04/05/06/15/16
- Manual verification:
  - one RTU scenario and one TCP scenario with external master tool

## Delivery
- Windows focused runtime
- `README.md` includes install/run/debug/packaging instructions
- `PyInstaller` packaging script for Windows executable
