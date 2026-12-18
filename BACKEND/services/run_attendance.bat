
@echo off
title Smart Attendance System

cd /d "C:\Users\HAI\Downloads\Project 1\Smart_Attendance_System\backend"

echo =====================================
echo   SMART ATTENDANCE SYSTEM
echo   10-Minute Attendance Session
echo =====================================
echo.

if not exist "venv\Scripts\python.exe" (
    echo ERROR: Python virtual environment not found!
    pause
    exit /b 1
)

venv\Scripts\python.exe -m services.mark_attendance2

echo.
echo Attendance session process ended.
pause
