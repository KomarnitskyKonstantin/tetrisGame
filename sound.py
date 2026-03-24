"""
sound.py — Фоновая музыка: меню и игра.

Использует pygame.mixer (только звуковую подсистему, без окна pygame).
Если pygame не установлен — игра работает без звука, ошибок не будет.

Файлы музыки кладутся в assets/sounds/:
  menu.mp3  — фоновая музыка меню
  game.mp3  — фоновая музыка игры
Поддерживаются форматы: .mp3, .ogg, .wav
"""
import os
from config import MUSIC_MENU, MUSIC_GAME, MUSIC_VOLUME

# ── пробуем инициализировать pygame.mixer ──
_mixer = None
try:
    import pygame
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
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
        self._current = None
        self._volume = MUSIC_VOLUME
        if _mixer:
            _mixer.music.set_volume(self._volume)

    def is_available(self):
        return _mixer is not None

    def play_menu(self):
        self._play(MUSIC_MENU, "menu")

    def play_game(self):
        self._play(MUSIC_GAME, "game")

    def stop(self):
        if _mixer:
            _mixer.music.fadeout(500)
            self._current = None

    def set_volume(self, vol):
        self._volume = max(0.0, min(1.0, vol))
        if _mixer:
            _mixer.music.set_volume(self._volume)

    def get_volume(self):
        return self._volume

    def _play(self, path, tag):
        """Запустить трек, если он не играет сейчас."""
        if not _mixer:
            return
        if self._current == tag:
            return  # уже играет
        if not os.path.exists(path):
            return  # файл не найден — молча пропускаем
        try:
            _mixer.music.load(path)
            _mixer.music.set_volume(self._volume)
            _mixer.music.play(loops=-1, fade_ms=1000)  # -1 = бесконечный цикл
            self._current = tag
        except Exception:
            self._current = None
