from __future__ import annotations

from modbus_slave_tool.app import build_app, create_main_window


def main() -> int:
    app = build_app()
    window = create_main_window()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
