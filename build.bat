@echo off
chcp 65001 >nul
echo ============================================
echo  EXPEDICORE - Build Romaneio de Separacao
echo ============================================
echo.

cd /d "%~dp0"

echo [1/3] Instalando dependencias...
python -m pip install -r requirements.txt pyinstaller --quiet
if errorlevel 1 goto erro

echo [2/3] Gerando executavel...
python -m PyInstaller romaneio.spec --noconfirm --clean
if errorlevel 1 goto erro

echo.
echo [OK] Executavel criado em:
echo      dist\RomaneioSeparacao\RomaneioSeparacao.exe
echo.
goto fim

:erro
echo.
echo [ERRO] Falha no build.
pause
exit /b 1

:fim
if not "%SILENT%"=="1" pause
