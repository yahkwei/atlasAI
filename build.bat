@echo off
echo Building Voice Assistant...

REM Create virtual environment if it doesn't exist
if not exist "venv-build" (
    python -m venv venv-build
    call venv-build\Scripts\activate
    pip install -r requirements.txt
    pip install pyinstaller
) else (
    call venv-build\Scripts\activate
)

REM Build executable
pyinstaller build.spec --clean

echo Build complete!
pause 