@echo off
title EzMaxSub - Local Full (offline, khong lien he EzMaxSoft)
chcp 65001 >nul
cd /d "%~dp0app"

echo ============================================
echo  EzMaxSub - CHE DO LOCAL HOAN TOAN
echo  - Chan toan bo ket noi EzMaxSoft
echo  - Chi dich bang key rieng (DeepSeek/OpenAI/Gemini)
echo  - Van co tinh nang Long tieng EverAI
echo ============================================
echo.

py -3.12 main_patched.py

echo.
echo App da thoat. Dong cua so nay de ket thuc.
pause
