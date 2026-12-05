@echo off
rem Double-click to open the ReplicNYAinator UI (chats + mind map) in your browser.
rem First run installs what it needs; later runs start in seconds. Close this window to stop.
cd /d "%~dp0"
set "UV=uv"
where uv >nul 2>nul
if errorlevel 1 (
  python -m uv --version >nul 2>nul
  if errorlevel 1 (
    echo Installing uv, the tool that sets up Python packages...
    python -m pip install --user uv
    if errorlevel 1 (
      echo Could not install uv. Install Python from python.org first, then run this again.
      pause
      exit /b 1
    )
  )
  set "UV=python -m uv"
)
%UV% run --extra mindmap --extra export replic chats ui
pause
