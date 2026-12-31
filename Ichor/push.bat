@echo off
rem Anevazei tin Ichor sto GitHub. Den svinei tipota pou yparxei idi ekei (p.x. to LICENSE).
setlocal
cd /d "%~dp0"
where git >nul 2>nul
if errorlevel 1 (
  echo Den vrethike to Git. To egkathisto...
  winget install --id Git.Git -e --silent --accept-source-agreements --accept-package-agreements
  set "PATH=%PATH%;C:\Program Files\Git\cmd"
)
set "REPO="
set /p REPO= Repository (Enter gia niko270576/ichor): 
if "%REPO%"=="" set "REPO=niko270576/ichor"
set /p ANS= Na anevei i Ichor sto %REPO%? (N/O): 
if /i not "%ANS%"=="N" goto end

set "WORK=%TEMP%\ichor-upload"
if exist "%WORK%" rmdir /s /q "%WORK%"
echo An anoixei parathyro tou GitHub, kane syndesi ekei.
git clone https://github.com/%REPO%.git "%WORK%"
if errorlevel 1 goto err

robocopy "%~dp0." "%WORK%" /E /XD .git __pycache__ /XF push.bat *.pyz *.jks >nul
if errorlevel 8 goto err

cd /d "%WORK%"
git config core.quotepath false
git config user.name "niko270576"
git config user.email "niko270576@users.noreply.github.com"
git checkout -q -B main
git add -A
git commit -m "Ichor 0.1 (pre-alpha)"
if errorlevel 1 goto err
git push -u origin main
if errorlevel 1 goto err
echo.
echo Etoimo! Anoixe to https://github.com/%REPO%
goto end

:err
echo.
echo Kati den pige kala. Des oti yparxei to repository %REPO% sto GitHub
echo kai steile mou ti grafei pio pano.

:end
pause
