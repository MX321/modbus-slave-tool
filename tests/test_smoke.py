def test_package_importable():
    import modbus_slave_tool

    assert modbus_slave_tool.__version__
