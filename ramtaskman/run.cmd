@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
if not defined UV_PROJECT_ENVIRONMENT set "UV_PROJECT_ENVIRONMENT=.venv"
set "TaskManPython=%UV_PROJECT_ENVIRONMENT%\Scripts\python.exe"
set "TaskManExit=1"
if not exist "%TaskManPython%" goto prepare

rem Run this checkout with the prepared environment. Startup never invokes uv.
set "PYTHONPATH=%CD%\src;%PYTHONPATH%"
"%TaskManPython%" -m ramtaskman %*
set "TaskManExit=%errorlevel%"
if "%TaskManExit%"=="0" goto done
rem Keep normal CLI errors distinct from a missing runtime or dependency.
"%TaskManPython%" -B -c "import psutil, textual" >nul 2>&1
if not errorlevel 1 goto done

:prepare
set "TaskManUv=uv"
if exist "..\.uv-cache\bootstrap\bin\uv.exe" set "TaskManUv=%CD%\..\.uv-cache\bootstrap\bin\uv.exe"
if not defined UV_CACHE_DIR set "UV_CACHE_DIR=%CD%\.uv-cache"
if not defined UV_PYTHON set "UV_PYTHON=3.13"
echo ramtaskman needs a working Python environment at "%UV_PROJECT_ENVIRONMENT%". 1>&2
echo Prepare it explicitly in Command Prompt with an installed Python and uv. 1>&2
echo   cd /d "%CD%" 1>&2
echo   set "UV_PYTHON_DOWNLOADS=never" 1>&2
echo   set "UV_CACHE_DIR=%UV_CACHE_DIR%" 1>&2
echo   "%TaskManUv%" sync --locked --inexact --python "%UV_PYTHON%" 1>&2

:done
popd
exit /b %TaskManExit%
