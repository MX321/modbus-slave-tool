# Modbus Slave Debugger Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a Windows desktop Modbus Slave debugger supporting RTU/TCP and live editable data blocks for Master debugging.

**Architecture:** Use a PySide6 GUI in the main thread and a background worker for Modbus server lifecycle. Keep protocol state in a thread-safe unified data model consumed by both UI and engine.

**Tech Stack:** Python 3.11+, PySide6, pymodbus, pytest

---

### Task 1: Bootstrap project skeleton

**Files:**
- Create: `pyproject.toml`
- Create: `README.md`
- Create: `src/modbus_slave_tool/__init__.py`
- Create: `src/modbus_slave_tool/main.py`
- Create: `src/modbus_slave_tool/app.py`
- Create: `tests/test_smoke.py`

**Step 1: Write the failing test**
```python
def test_package_importable():
    import modbus_slave_tool
    assert modbus_slave_tool.__version__
```

**Step 2: Run test to verify it fails**
Run: `pytest tests/test_smoke.py -q`
Expected: FAIL due to missing package/module.

**Step 3: Write minimal implementation**
- Add package init with `__version__`.
- Add minimal app entrypoint.

**Step 4: Run test to verify it passes**
Run: `pytest tests/test_smoke.py -q`
Expected: PASS.

**Step 5: Commit**
```bash
git add pyproject.toml README.md src tests
git commit -m "chore: bootstrap modbus slave tool skeleton"
```

### Task 2: Implement thread-safe Modbus data model

**Files:**
- Create: `src/modbus_slave_tool/model/store.py`
- Create: `tests/model/test_store.py`

**Step 1: Write failing tests**
- Validate read/write bounds and value constraints.
- Validate block sizes and bulk operations.

**Step 2: Run tests to verify failures**
Run: `pytest tests/model/test_store.py -q`
Expected: FAIL for missing class/methods.

**Step 3: Write minimal implementation**
- Build `ModbusDataStore` with locking.
- APIs: read/write coils, discretes, inputs, holdings.

**Step 4: Run tests to verify pass**
Run: `pytest tests/model/test_store.py -q`
Expected: PASS.

**Step 5: Commit**
```bash
git add src/modbus_slave_tool/model/store.py tests/model/test_store.py
git commit -m "feat: add thread-safe modbus datastore"
```

### Task 3: Implement TCP slave engine integration

**Files:**
- Create: `src/modbus_slave_tool/engine/tcp_server.py`
- Create: `tests/engine/test_tcp_engine.py`

**Step 1: Write failing tests**
- Start/stop lifecycle test.
- Master write then read returns updated values.

**Step 2: Run tests to verify failures**
Run: `pytest tests/engine/test_tcp_engine.py -q`
Expected: FAIL due to missing engine.

**Step 3: Write minimal implementation**
- Implement async TCP server wrapper and background worker hooks.
- Map FC03/04/05/06/15/16 to model operations.

**Step 4: Run tests to verify pass**
Run: `pytest tests/engine/test_tcp_engine.py -q`
Expected: PASS.

**Step 5: Commit**
```bash
git add src/modbus_slave_tool/engine/tcp_server.py tests/engine/test_tcp_engine.py
git commit -m "feat: add modbus tcp slave engine"
```

### Task 4: Implement RTU slave engine scaffolding

**Files:**
- Create: `src/modbus_slave_tool/engine/rtu_server.py`
- Create: `tests/engine/test_rtu_config.py`

**Step 1: Write failing tests**
- Validate RTU config parsing and serial settings normalization.

**Step 2: Run tests to verify failures**
Run: `pytest tests/engine/test_rtu_config.py -q`
Expected: FAIL due to missing code.

**Step 3: Write minimal implementation**
- Add RTU config object and startup validation.
- Add graceful error when serial backend unavailable.

**Step 4: Run tests to verify pass**
Run: `pytest tests/engine/test_rtu_config.py -q`
Expected: PASS.

**Step 5: Commit**
```bash
git add src/modbus_slave_tool/engine/rtu_server.py tests/engine/test_rtu_config.py
git commit -m "feat: add rtu server scaffolding and validation"
```

### Task 5: Build PySide6 GUI for config/data/logs

**Files:**
- Create: `src/modbus_slave_tool/ui/main_window.py`
- Modify: `src/modbus_slave_tool/app.py`
- Create: `tests/ui/test_main_window.py`

**Step 1: Write failing tests**
- App window builds and default protocol selector exists.

**Step 2: Run tests to verify failures**
Run: `pytest tests/ui/test_main_window.py -q`
Expected: FAIL due to missing window.

**Step 3: Write minimal implementation**
- Build main window with:
  - protocol selector (TCP/RTU)
  - start/stop buttons
  - register table tabs
  - log panel

**Step 4: Run tests to verify pass**
Run: `pytest tests/ui/test_main_window.py -q`
Expected: PASS.

**Step 5: Commit**
```bash
git add src/modbus_slave_tool/ui/main_window.py src/modbus_slave_tool/app.py tests/ui/test_main_window.py
git commit -m "feat: add basic desktop ui"
```

### Task 6: Wire UI to engine and persistence

**Files:**
- Create: `src/modbus_slave_tool/persistence/session.py`
- Modify: `src/modbus_slave_tool/ui/main_window.py`
- Create: `tests/persistence/test_session.py`

**Step 1: Write failing tests**
- Save/load roundtrip for protocol/data settings.

**Step 2: Run tests to verify failures**
Run: `pytest tests/persistence/test_session.py -q`
Expected: FAIL due to missing serializer.

**Step 3: Write minimal implementation**
- JSON serializer/deserializer.
- UI actions for save/load.

**Step 4: Run tests to verify pass**
Run: `pytest tests/persistence/test_session.py -q`
Expected: PASS.

**Step 5: Commit**
```bash
git add src/modbus_slave_tool/persistence/session.py src/modbus_slave_tool/ui/main_window.py tests/persistence/test_session.py
git commit -m "feat: add session persistence"
```

### Task 7: Final verification and packaging helper

**Files:**
- Create: `scripts/package_windows.ps1`
- Modify: `README.md`

**Step 1: Write failing verification checklist**
- Document expected commands and outputs.

**Step 2: Run full tests**
Run: `pytest -q`
Expected: PASS.

**Step 3: Add packaging script**
- Add PyInstaller command wrapper script.

**Step 4: Re-run key checks**
Run: `pytest -q`
Expected: PASS.

**Step 5: Commit**
```bash
git add scripts/package_windows.ps1 README.md
git commit -m "docs: add packaging and verification workflow"
```
