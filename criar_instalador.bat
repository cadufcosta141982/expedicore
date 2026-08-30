@echo off
chcp 65001 >nul
echo ============================================
echo  EXPEDICORE - Criar Instalador
echo ============================================
echo.

cd /d "%~dp0"

set SILENT=1
call build.bat
set SILENT=
if errorlevel 1 exit /b 1

echo [3/3] Gerando instalador com Inno Setup...

set ISCC=
if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" set ISCC=C:\Program Files (x86)\Inno Setup 6\ISCC.exe
if exist "C:\Program Files\Inno Setup 6\ISCC.exe" set ISCC=C:\Program Files\Inno Setup 6\ISCC.exe

if "%ISCC%"=="" (
    echo.
    echo [AVISO] Inno Setup nao encontrado.
    echo Baixe em: https://jrsoftware.org/isdl.php
    echo Depois execute novamente este arquivo.
    echo.
    echo O executavel ja esta pronto em:
    echo dist\RomaneioSeparacao\RomaneioSeparacao.exe
    pause
    exit /b 0
)

"%ISCC%" "installer\installer.iss"
if errorlevel 1 goto erro

echo.
echo [OK] Instalador criado em:
echo      dist\installer\EXPEDICORE_Romaneio_Setup.exe
echo.
pause
exit /b 0

:erro
echo.
echo [ERRO] Falha ao criar instalador.
pause
exit /b 1
