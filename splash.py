"""
splash.py — Приветственный экран (заставка).

ОТЛИЧИЕ ОТ tkinter-версии:
  В tkinter-версии Splash создавал Frame + Canvas в главном окне tk.Tk.
  В pygame-версии SplashScreen — это класс с методами handle_events, update, draw.
  Main.py вызывает их каждый кадр, пока state == "splash".

  Фоновое изображение загружается как pygame.Surface через pygame.image.load()
  (или PIL.Image если файл несовместим с pygame напрямую).
"""
import pygame
from config import SCREEN_W, SCREEN_H, BG_PATH
import os


class SplashScreen:
    """
    Экран приветствия.

    Показывает текст и кнопку «Продолжить».
    При нажатии Enter/Space/клике по кнопке — переходит к меню.
    """

    def __init__(self, bg_surf=None):
        """
        bg_surf — pygame.Surface с фоновым изображением (или None).
        """
        self._bg = bg_surf

        # Шрифты
        self._font_big = pygame.font.SysFont("Georgia", 28, bold=True)
        self._font_btn = pygame.font.SysFont("Arial", 22, bold=True)
        self._font_spark = pygame.font.SysFont("Arial", 32, bold=True)

        # Текст приветствия (разбит на строки)
        self._lines = [
            "Привет, дорогой эспер!",
            "",
            "Хочешь улучшить свой уровень",
            "и стать самым сильным",
            "в Академия Сити?",
            "",
            "Тогда вперёд!",
        ]

        # Кнопка «Продолжить»
        btn_w, btn_h = 280, 54
        self._btn_rect = pygame.Rect(
            (SCREEN_W - btn_w) // 2,
            SCREEN_H - 120,
            btn_w, btn_h
        )

    def handle_events(self, events):
        """
        Возвращает None (остаться) или "menu" (перейти в меню).

        БЫЛО (tkinter): parent.bind("<Return>", ...) + parent.bind("<space>", ...)
        СТАЛО (pygame): проверяем события в списке events
        """
        for event in events:
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    return "menu"
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self._btn_rect.collidepoint(event.pos):
                    return "menu"
        return None

    def update(self, dt):
        """Обновить анимацию (пока нет, оставим заглушку)."""
        pass

    def draw(self, screen):
        """
        Нарисовать экран заставки.

        БЫЛО (tkinter): Canvas.create_image() + Canvas.create_text()
        СТАЛО (pygame): screen.blit() + pygame.draw.rect() + font.render()
        """
        # Фон
        if self._bg:
            # Масштабировать фон под размер экрана
            scaled = pygame.transform.scale(self._bg, (SCREEN_W, SCREEN_H))
            screen.blit(scaled, (0, 0))
            # Полупрозрачное затемнение поверх фона
            dark = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            dark.fill((0, 0, 0, 130))
            screen.blit(dark, (0, 0))
        else:
            screen.fill((10, 10, 26))

        # Молнии вверху (декоративно)
        spark_surf = self._font_spark.render("* * *", True, (255, 215, 0))
        screen.blit(spark_surf, (SCREEN_W // 2 - spark_surf.get_width() // 2, 40))

        # Текст приветствия (по центру экрана)
        text_y = SCREEN_H // 2 - len(self._lines) * 36 // 2 - 40
        for line in self._lines:
            if line:
                surf = self._font_big.render(line, True, (255, 255, 255))
                screen.blit(surf, (SCREEN_W // 2 - surf.get_width() // 2, text_y))
            text_y += 42

        # Молнии внизу (декоративно)
        spark2_surf = self._font_spark.render("* * *", True, (255, 215, 0))
        screen.blit(spark2_surf, (SCREEN_W // 2 - spark2_surf.get_width() // 2,
                                   self._btn_rect.y - 50))

        # Кнопка «Продолжить →»
        hover = self._btn_rect.collidepoint(pygame.mouse.get_pos())
        btn_color = (46, 204, 113) if hover else (39, 174, 96)
        pygame.draw.rect(screen, btn_color, self._btn_rect, border_radius=10)

        btn_surf = self._font_btn.render("Продолжить  >>", True, (255, 255, 255))
        screen.blit(btn_surf, (self._btn_rect.centerx - btn_surf.get_width() // 2,
                               self._btn_rect.centery - btn_surf.get_height() // 2))

        # Подсказка «Enter / Space»
        hint_font = pygame.font.SysFont("Arial", 13)
        hint = hint_font.render("или нажми Enter / Пробел", True, (85, 85, 85))
        screen.blit(hint, (SCREEN_W // 2 - hint.get_width() // 2,
                            self._btn_rect.bottom + 10))
