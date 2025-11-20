@echo off
setlocal

set "VENV_DIR=.venv"
set "MODULE=v2v.app"

if not exist "%VENV_DIR%" (
  echo Creating virtual environment...
  python -m venv "%VENV_DIR%"
)
call "%VENV_DIR%\Scripts\activate.bat"

set "PYTHONPATH=%CD%\src"

for %%P in (pygame numpy simpy) do (
  python -c "import importlib.util,sys;sys.exit(0 if importlib.util.find_spec('%%P') else 1)"
  if errorlevel 1 (
    python -m pip install %%P
  )
)

echo Launching V2V simulation...
python -m %MODULE% %*
endlocal
