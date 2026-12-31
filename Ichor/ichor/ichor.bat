@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY (python --version >nul 2>&1 && set "PY=python")
if not defined PY goto nopython
%PY% -c "import numpy" >nul 2>&1 || (echo  Egkathisto ti numpy... & %PY% -m pip install --user -q numpy)
if "%~1"=="" (
  echo.
  echo  Glossa Ichor (Ixor): etoimi.
  echo  Gia na trexeis ena programma:   ichor examples\onoma.nous
  echo  Gia elegxo xoris na trexei:     ichor check examples\onoma.nous
  echo.
  cmd /k
  exit /b
)
%PY% nous.py %*
exit /b
:nopython
echo.
echo  Xreiazetai i Python kai den einai egkatestimeni.
choice /c NO /m " Na tin egkatastiso tora? (N=nai, O=oxi)"
if errorlevel 2 exit /b
winget install -e --id Python.Python.3.13
echo.
echo  Kleise auto to parathyro kai anoixe xana to arxeio.
pause
