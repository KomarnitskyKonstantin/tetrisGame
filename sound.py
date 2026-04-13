"""
sound.py — Фоновая музыка: меню и игра.

Использует pygame.mixer (звуковую подсистему pygame).
В pygame-версии mixer.init() НЕ вызывается отдельно здесь — он инициализируется
вместе с pygame.init() в main.py. Это отличие от tkinter-версии, где mixer.init()
вызывался в этом файле независимо.

Если pygame не установлен — игра работает без звука, ошибок не будет.

Файлы музыки кладутся в assets/sounds/:
  menu.mp3  — фоновая музыка меню
  game.mp3  — фоновая музыка игры
Поддерживаются форматы: .mp3, .ogg, .wav
"""
import os
from config import MUSIC_MENU, MUSIC_GAME, MUSIC_VOLUME

# ── пробуем получить доступ к pygame.mixer ──
# Мы НЕ инициализируем mixer здесь — это делает main.py через pygame.init()
_mixer = None
try:
    import pygame
    # Просто импортируем — инициализация будет в main.py
    _mixer = pygame.mixer
except Exception:
    pass


class MusicManager:
    """
    Управление фоновой музыкой.

    Методы:
        play_menu()    — включить музыку меню (зацикленно)
        play_game()    — включить музыку игры (зацикленно)
        stop()         — остановить музыку
        set_volume(v)  — установить громкость (0.0 — 1.0)
        is_available()  — работает ли звуковая система
    """

    def __init__(self):
        self._current = None   # текущий тег трека ("menu" или "game")
        self._volume = MUSIC_VOLUME

    def is_available(self):
        """Проверить, доступен ли pygame.mixer."""
        if _mixer is None:
            return False
        try:
            return _mixer.get_init() is not None
        except Exception:
            return False

    def play_menu(self):
        self._play(MUSIC_MENU, "menu")

    def play_game(self):
        self._play(MUSIC_GAME, "game")

    def stop(self):
        """Остановить музыку с плавным затуханием."""
        if self.is_available():
            _mixer.music.fadeout(500)
            self._current = None

    def set_volume(self, vol):
        """Установить громкость (0.0 — 1.0)."""
        self._volume = max(0.0, min(1.0, vol))
        if self.is_available():
            _mixer.music.set_volume(self._volume)

    def get_volume(self):
        return self._volume

    def _play(self, path, tag):
        """Запустить трек, если он не играет сейчас."""
        if not self.is_available():
            return
        if self._current == tag:
            return  # уже играет — ничего не делаем
        if not os.path.exists(path):
            return  # файл не найден — молча пропускаем
        try:
            _mixer.music.load(path)
            _mixer.music.set_volume(self._volume)
            _mixer.music.play(loops=-1, fade_ms=1000)  # -1 = бесконечный цикл
            self._current = tag
        except Exception:
            self._current = None
