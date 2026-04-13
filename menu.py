"""
menu.py — Главное меню.

ОТЛИЧИЕ ОТ tkinter-версии:
  В tkinter Menu создавал Frame с виджетами (Label, Button, Scale).
  В pygame MenuScreen — класс-экран с handle_events/update/draw.

  Интерактивные элементы:
    - Кнопки ◀/▶ для выбора уровня (pygame.Rect + collidepoint)
    - Кнопки ◀/▶ для регулировки громкости
    - Кнопки «Начать», «Рекорды», «Выйти»
    - Превью персонажа (MenuCharacterPreview из characters.py)

  RecordsWindow → RecordsScreen (модальный экран поверх меню)
"""
import pygame
import sys
from config import (ESPER_MIN, ESPER_MAX, ESPER_LEVELS,
                    DEFAULT_COLS, DEFAULT_ROWS, DEFAULT_ESPER,
                    SCREEN_W, SCREEN_H)
from records import RecordsScreen
from characters import MenuCharacterPreview


class MenuScreen:
    """
    Главное меню.

    Возвращает из handle_events():
      None          — остаться в меню
      "splash"      — не используется
      "quit"        — выйти из игры
      dict          — начать игру: {"state": "game", "cols":..., "rows":..., ...}
    """

    def __init__(self, bg_surf=None, records_mgr=None, music=None):
        self._bg = bg_surf
        self.records_mgr = records_mgr
        self.music = music

        self.cols = DEFAULT_COLS
        self.rows = DEFAULT_ROWS
        self.esper = DEFAULT_ESPER

        # Шрифты
        self._font_title = pygame.font.SysFont("Arial", 52, bold=True)
        self._font_sub = pygame.font.SysFont("Arial", 18)
        self._font_label = pygame.font.SysFont("Arial", 16)
        self._font_val = pygame.font.SysFont("Consolas", 22, bold=True)
        self._font_btn = pygame.font.SysFont("Arial", 20, bold=True)
        self._font_btn_sm = pygame.font.SysFont("Arial", 16, bold=True)
        self._font_bar = pygame.font.SysFont("Consolas", 14)
        self._font_hint = pygame.font.SysFont("Arial", 13)

        # Объём музыки (0–10)
        if music and music.is_available():
            self._vol_val = int(music.get_volume() * 10)
        else:
            self._vol_val = 5

        # Позиции элементов управления
        # Левая колонка: x=60..420
        # Правая колонка (персонаж): x=460..700
        self._left_x = 60
        self._settings_y = 200   # Y начала блока настроек

        # Кнопки управления уровнем
        ctrl_y = self._settings_y + 10
        self._btn_esper_l = pygame.Rect(self._left_x + 130, ctrl_y, 36, 36)
        self._btn_esper_r = pygame.Rect(self._left_x + 200, ctrl_y, 36, 36)

        # Кнопки громкости
        vol_y = ctrl_y + 60
        self._btn_vol_l = pygame.Rect(self._left_x + 130, vol_y, 36, 36)
        self._btn_vol_r = pygame.Rect(self._left_x + 200, vol_y, 36, 36)

        # Основные кнопки
        main_y = self._settings_y + 180
        btn_w, btn_h = 280, 52
        bx = self._left_x
        self._btn_start = pygame.Rect(bx, main_y, btn_w, btn_h)
        self._btn_records = pygame.Rect(bx, main_y + 65, btn_w, 44)
        self._btn_quit = pygame.Rect(bx, main_y + 120, btn_w, 44)

        # Превью персонажа (правая часть экрана)
        preview_x = 500
        preview_y = self._settings_y - 20
        self._char_preview = MenuCharacterPreview(preview_x, preview_y, self.esper)

        # Модальный экран рекордов (None если не открыт)
        self._records_screen = None

    def handle_events(self, events):
        """
        Обработать события.

        Возвращает:
          None         — остаться в меню
          "quit"       — выйти
          dict         — запустить игру
        """
        # Если открыт экран рекордов — отдаём события ему
        if self._records_screen:
            result = self._records_screen.handle_events(events)
            if result == "close":
                self._records_screen = None
            return None

        # Передать события превью персонажа (кнопки ◀ ▶)
        self._char_preview.handle_events(events)

        for event in events:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    return self._make_start()
                if event.key == pygame.K_ESCAPE:
                    return "quit"

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                pos = event.pos

                # Уровень эспера ◀ ▶
                if self._btn_esper_l.collidepoint(pos):
                    self._adj_esper(-1)
                elif self._btn_esper_r.collidepoint(pos):
                    self._adj_esper(1)

                # Громкость ◀ ▶
                elif self._btn_vol_l.collidepoint(pos):
                    self._adj_vol(-1)
                elif self._btn_vol_r.collidepoint(pos):
                    self._adj_vol(1)

                # Кнопки действий
                elif self._btn_start.collidepoint(pos):
                    return self._make_start()
                elif self._btn_records.collidepoint(pos):
                    if self.records_mgr:
                        self._records_screen = RecordsScreen(self.records_mgr)
                elif self._btn_quit.collidepoint(pos):
                    return "quit"

        return None

    def _adj_esper(self, delta):
        """Изменить уровень эспера."""
        self.esper = max(ESPER_MIN, min(ESPER_MAX, self.esper + delta))
        # Обновить список персонажей для нового уровня
        self._char_preview.set_level(self.esper)

    def _adj_vol(self, delta):
        """Изменить громкость музыки."""
        if self.music and self.music.is_available():
            self._vol_val = max(0, min(10, self._vol_val + delta))
            self.music.set_volume(self._vol_val / 10.0)

    def _make_start(self):
        """Сформировать словарь для запуска игры."""
        char_index = self._char_preview.get_char_index()
        return {
            "state": "game",
            "cols": self.cols,
            "rows": self.rows,
            "esper": self.esper,
            "char_index": char_index,
        }

    def update(self, dt):
        """Обновить превью персонажа."""
        self._char_preview.update(dt)

    def draw(self, screen):
        """Нарисовать меню."""
        # Фон
        if self._bg:
            scaled = pygame.transform.scale(self._bg, (SCREEN_W, SCREEN_H))
            screen.blit(scaled, (0, 0))
            # Затемнение 50%
            dark = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            dark.fill((0, 0, 10, 128))
            screen.blit(dark, (0, 0))
        else:
            screen.fill((10, 10, 26))

        # Заголовок
        title_surf = self._font_title.render("ТЕТРИС", True, (0, 212, 255))
        screen.blit(title_surf, (self._left_x, 60))

        sub_surf = self._font_sub.render("A C A D E M Y   C I T Y", True, (255, 215, 0))
        screen.blit(sub_surf, (self._left_x, 120))

        # Декоративная линия под заголовком
        pygame.draw.line(screen, (0, 212, 255),
                         (self._left_x, 150), (self._left_x + 380, 150), 2)

        # ── Блок настроек ──
        sy = self._settings_y

        # Уровень эспера
        self._draw_ctrl_row(screen, sy,
                            "Уровень эспера:", str(self.esper),
                            self._btn_esper_l, self._btn_esper_r,
                            val_color=(255, 215, 0))

        # Полоска эспера
        filled = "▰" * (self.esper + 1) + "▱" * (ESPER_MAX - self.esper)
        lvl_info = ESPER_LEVELS.get(self.esper, {})
        bar_text = f"{filled}  {lvl_info.get('label', '')}"
        bar_surf = self._font_bar.render(bar_text, True, (255, 215, 0))
        screen.blit(bar_surf, (self._left_x, sy + 40))

        # Громкость (если звук доступен)
        if self.music and self.music.is_available():
            vol_y = sy + 60
            self._draw_ctrl_row(screen, vol_y,
                                "Музыка:", str(self._vol_val),
                                self._btn_vol_l, self._btn_vol_r,
                                val_color=(0, 255, 136))
            vol_filled = "▰" * self._vol_val + "▱" * (10 - self._vol_val)
            vol_bar_text = f"{vol_filled}  {'ВЫКЛ' if self._vol_val == 0 else ''}"
            vol_bar_surf = self._font_bar.render(vol_bar_text, True, (0, 255, 136))
            screen.blit(vol_bar_surf, (self._left_x, vol_y + 40))

        # ── Кнопки действий ──
        mouse = pygame.mouse.get_pos()

        # «Начать игру»
        start_color = (46, 204, 113) if self._btn_start.collidepoint(mouse) else (39, 174, 96)
        pygame.draw.rect(screen, start_color, self._btn_start, border_radius=10)
        start_surf = self._font_btn.render("Начать игру", True, (255, 255, 255))
        screen.blit(start_surf, (self._btn_start.centerx - start_surf.get_width() // 2,
                                  self._btn_start.centery - start_surf.get_height() // 2))

        # «Рекорды»
        rec_color = (68, 88, 120) if self._btn_records.collidepoint(mouse) else (44, 62, 80)
        pygame.draw.rect(screen, rec_color, self._btn_records, border_radius=8)
        rec_surf = self._font_btn_sm.render("Рекорды", True, (255, 215, 0))
        screen.blit(rec_surf, (self._btn_records.centerx - rec_surf.get_width() // 2,
                                self._btn_records.centery - rec_surf.get_height() // 2))

        # «Выйти»
        quit_color = (210, 70, 60) if self._btn_quit.collidepoint(mouse) else (192, 57, 43)
        pygame.draw.rect(screen, quit_color, self._btn_quit, border_radius=8)
        quit_surf = self._font_btn_sm.render("Выйти", True, (255, 255, 255))
        screen.blit(quit_surf, (self._btn_quit.centerx - quit_surf.get_width() // 2,
                                 self._btn_quit.centery - quit_surf.get_height() // 2))

        # ── Подсказка по управлению ──
        hint = "WASD / стрелки — управление  |  Пробел — сброс  |  B — способность"
        hint_surf = self._font_hint.render(hint, True, (85, 85, 85))
        screen.blit(hint_surf, (self._left_x, SCREEN_H - 40))

        # ── Превью персонажа (правая часть) ──
        # Заголовок «За кого играть?»
        char_title = self._font_label.render("За какого эспера играть?",
                                              True, (0, 212, 255))
        screen.blit(char_title, (490, self._settings_y - 50))
        self._char_preview.draw(screen)

        # ── Модальный экран рекордов ──
        if self._records_screen:
            self._records_screen.draw(screen)

    def _draw_ctrl_row(self, screen, y, label, value, btn_l, btn_r, val_color=(255, 255, 255)):
        """Нарисовать строку управления: [Метка]  [◀]  [Значение]  [▶]."""
        mouse = pygame.mouse.get_pos()

        # Метка
        lbl_surf = self._font_label.render(label, True, (200, 200, 200))
        screen.blit(lbl_surf, (self._left_x, y + 8))

        # Кнопка ◀
        l_color = (80, 100, 130) if btn_l.collidepoint(mouse) else (44, 62, 80)
        pygame.draw.rect(screen, l_color, btn_l, border_radius=6)
        l_surf = self._font_btn_sm.render("<", True, (255, 255, 255))
        screen.blit(l_surf, (btn_l.centerx - l_surf.get_width() // 2,
                              btn_l.centery - l_surf.get_height() // 2))

        # Значение
        val_surf = self._font_val.render(value, True, val_color)
        val_x = btn_l.right + 8
        screen.blit(val_surf, (val_x, y + 4))

        # Кнопка ▶
        r_color = (80, 100, 130) if btn_r.collidepoint(mouse) else (44, 62, 80)
        pygame.draw.rect(screen, r_color, btn_r, border_radius=6)
        r_surf = self._font_btn_sm.render(">", True, (255, 255, 255))
        screen.blit(r_surf, (btn_r.centerx - r_surf.get_width() // 2,
                              btn_r.centery - r_surf.get_height() // 2))
