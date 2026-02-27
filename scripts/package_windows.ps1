param(
    [string]$Python = ".venv\\Scripts\\python.exe"
)

if (!(Test-Path $Python)) {
    Write-Error "Python executable not found at $Python"
    exit 1
}

& $Python -m pip install pyinstaller
& $Python -m PyInstaller --name ModbusSlaveTool --noconfirm --windowed --paths src `
  --add-binary "C:\Python314\VCRUNTIME140_1.dll;." `
  --add-binary "C:\Windows\System32\MSVCP140.dll;." `
  src/modbus_slave_tool/main.py
Write-Host "Build complete: dist/ModbusSlaveTool"
