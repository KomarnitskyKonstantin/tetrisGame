@echo off
echo ============================================
echo   Сборка Tetris Academy City в .exe
echo ============================================
echo.

:: Проверяем Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ОШИБКА] Python не найден! Установи Python 3.8+ с python.org
    echo Не забудь поставить галочку "Add Python to PATH" при установке.
    pause
    exit /b 1
)

:: Устанавливаем зависимости
echo [1/3] Устанавливаю зависимости...
pip install pyinstaller Pillow pygame --quiet
if errorlevel 1 (
    echo [ОШИБКА] Не удалось установить пакеты
    pause
    exit /b 1
)

:: Собираем exe
echo [2/3] Собираю .exe (это займёт 1-2 минуты)...
pyinstaller tetris.spec --noconfirm --clean
if errorlevel 1 (
    echo [ОШИБКА] Сборка не удалась
    pause
    exit /b 1
)

echo.
echo [3/3] Готово!
echo.
echo ============================================
echo   Файл: dist\Tetris_AcademyCity.exe
echo ============================================
echo.
echo Можешь скопировать этот .exe куда угодно —
echo он полностью самостоятельный (картинка внутри).
echo.
pause
