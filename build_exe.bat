@echo off
REM Build WebMaster.exe (one-file, windowed) with PyInstaller.
REM Output: dist\WebMaster.exe

echo === Installing build dependency (PyInstaller) ===
python -m pip install --quiet pyinstaller

echo === Building WebMaster.exe ===
python -m PyInstaller WebMaster.spec --noconfirm --clean

echo.
echo Done. The executable is at: dist\WebMaster.exe
pause
