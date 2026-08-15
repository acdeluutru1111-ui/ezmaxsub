@echo off
title EzMaxSub - Fake Devices (EzMaxSoft translate + EverAI)
chcp 65001 >nul
cd /d "%~dp0app"

echo ============================================
echo  EzMaxSub - CHE DO FAKE DEVICE
echo  - Dung duoc EzMaxSoft translate (de)
echo  - Co tinh nang Long tieng EverAI
echo ============================================
echo.

py -3.12 main_fakedevice.py

echo.
echo App da thoat. Dong cua so nay de ket thuc.
pause
