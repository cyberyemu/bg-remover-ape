@echo off
title AI Background Remover - First Time Setup
echo ============================================
echo   AI Background Remover - First Time Setup
echo   This will take a few minutes...
echo ============================================
echo.

echo [1/4] Creating environment...
python -m venv venv
if errorlevel 1 (
    echo.
    echo ERROR: Python not found. Please install Python from https://python.org
    echo Make sure to check "Add Python to PATH" during installation.
    pause
    exit /b 1
)

echo.
echo [2/4] Installing packages...
venv\Scripts\pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo ERROR: Package installation failed. Check your internet connection.
    pause
    exit /b 1
)

echo.
echo [3/4] Creating desktop shortcut...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ws = New-Object -ComObject WScript.Shell; ^
   $sc = $ws.CreateShortcut([Environment]::GetFolderPath('Desktop') + '\Background Remover.lnk'); ^
   $sc.TargetPath = '%~dp0START.bat'; ^
   $sc.WorkingDirectory = '%~dp0'; ^
   $sc.WindowStyle = 1; ^
   $sc.Description = 'AI Background Remover'; ^
   $sc.IconLocation = 'shell32.dll,22'; ^
   $sc.Save()"

echo.
echo [4/4] Done!
echo ============================================
echo   Setup complete!
echo.
echo   A shortcut called "Background Remover"
echo   has been placed on your Desktop.
echo.
echo   TO PIN TO TASKBAR:
echo   Right-click the desktop shortcut
echo   and select "Pin to taskbar"
echo ============================================
echo.
pause
