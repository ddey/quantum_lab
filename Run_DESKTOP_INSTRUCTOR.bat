@echo off
REM ====================================================================
REM  Quantum Tunnelling Experiment (INSTRUCTOR)
REM  As the student version, but also shows the answer key.
REM
REM  Finds a usable Python automatically: Anaconda first, then the
REM  Windows "py" launcher, then python on the PATH.  Each candidate is
REM  tested for numpy and matplotlib before it is accepted, so a Python
REM  without the libraries is skipped rather than failing halfway.
REM ====================================================================
title Quantum Tunnelling Experiment (INSTRUCTOR)
cd /d "%~dp0"
set TUNNELING_INSTRUCTOR=1

set "PYCMD="

REM --- 1. Anaconda / Miniconda in the usual places ---------------------
for %%P in (
    "%USERPROFILE%\anaconda3\python.exe"
    "%USERPROFILE%\miniconda3\python.exe"
    "%LOCALAPPDATA%\anaconda3\python.exe"
    "%LOCALAPPDATA%\Continuum\anaconda3\python.exe"
    "C:\ProgramData\Anaconda3\python.exe"
    "C:\ProgramData\Miniconda3\python.exe"
    "C:\Anaconda3\python.exe"
    "C:\Users\Public\Anaconda3\python.exe"
) do (
    if not defined PYCMD if exist %%P (
        %%P -c "import numpy, matplotlib" >nul 2>&1
        if not errorlevel 1 set "PYCMD=%%P"
    )
)

REM --- 2. the Windows Python launcher ---------------------------------
if not defined PYCMD (
    py -3 -c "import numpy, matplotlib" >nul 2>&1
    if not errorlevel 1 set "PYCMD=py -3"
)

REM --- 3. python on the PATH ------------------------------------------
if not defined PYCMD (
    python -c "import numpy, matplotlib" >nul 2>&1
    if not errorlevel 1 set "PYCMD=python"
)

if not defined PYCMD (
    echo.
    echo  Could not find a Python with numpy and matplotlib installed.
    echo.
    echo  If Python is installed, add the two libraries:
    echo      pip install numpy matplotlib
    echo  or, with Anaconda:
    echo      conda install numpy matplotlib -y
    echo.
    echo  If Python is not installed, get it from python.org or install
    echo  Anaconda, then run this file again.
    echo.
    pause
    exit /b 1
)

echo.
echo  Using: %PYCMD%
echo.
%PYCMD% "tunneling_app.py"

echo.
echo  The experiment has closed.
pause
