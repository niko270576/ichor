@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY (python --version >nul 2>&1 && set "PY=python")
if not defined PY goto nopython
%PY% -c "import numpy" >nul 2>&1 || (echo  Installing numpy... & %PY% -m pip install --user -q numpy)
if "%~1"=="" (
  echo.
  echo  Ichor is ready.
  echo  To run a program:          ichor examples\name.nous
  echo  To check without running:  ichor check examples\name.nous
  echo.
  cmd /k
  exit /b
)
%PY% nous.py %*
exit /b
:nopython
echo.
echo  Python is needed and isn't installed.
choice /c YN /m " Install it now?"
if errorlevel 2 exit /b
winget install -e --id Python.Python.3.13
echo.
echo  Close this window and open the file again.
pause
