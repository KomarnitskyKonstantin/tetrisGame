"""
main.py — Точка входа. Запускай: python main.py

ОТЛИЧИЕ ОТ tkinter-версии:
  В tkinter-версии был класс App с tk.Tk() и mainloop().
  Вся логика переключения экранов строилась через Toplevel-окна.

  В pygame-версии используется паттерн «state machine» (машина состояний):
  - Одно окно pygame (SCREEN_W x SCREEN_H)
  - Один главный цикл (while running)
  - Текущее состояние: "splash", "menu", "game"
  - Каждое состояние — отдельный объект-экран с методами:
      handle_events(events) → None или следующее состояние
      update(dt)            → обновить логику
      draw(screen)          → нарисовать кадр

ГЛАВНЫЙ ЦИКЛ PYGAME:
  while running:
    1. pygame.event.get() — собрать все события
    2. screen.handle_events(events) — передать экрану
    3. screen.update(dt) — обновить логику
    4. screen.draw(pygame_screen) — нарисовать кадр
    5. pygame.display.flip() — показать кадр
    6. clock.tick(60) — ограничить до 60 FPS, получить dt
"""
import sys
import os
import pygame

from config import SCREEN_W, SCREEN_H, BG_PATH
from sound import MusicManager
from records import RecordsManager
from splash import SplashScreen
from menu import MenuScreen
from game import GameScreen


def load_bg_surface():
    """
    Загрузить фоновое изображение как pygame.Surface.

    БЫЛО (tkinter): PIL.Image → ImageTk.PhotoImage
    СТАЛО (pygame): PIL.Image → pygame.Surface (через pil_to_surf)
                    или pygame.image.load() напрямую
    """
    if not os.path.exists(BG_PATH):
        return None
    try:
        # Сначала пробуем PIL (более совместимо с разными форматами)
        from PIL import Image
        img = Image.open(BG_PATH).convert("RGBA")
        data = img.tobytes()
        surf = pygame.image.frombuffer(data, img.size, "RGBA").convert_alpha()
        return surf
    except Exception:
        pass
    # Fallback: загрузить через pygame напрямую
    try:
        return pygame.image.load(BG_PATH).convert_alpha()
    except Exception:
        return None


def main():
    """
    Главная функция — инициализирует pygame и запускает state machine.
    """
    # ── Инициализация pygame ──
    # pygame.init() инициализирует ВСЕ модули pygame (display, mixer, font и т.д.)
    # В tkinter-версии каждый модуль инициализировался отдельно.
    pygame.init()

    # Создать окно
    # pygame.DOUBLEBUF — двойная буферизация (плавная анимация без мерцания)
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H), pygame.DOUBLEBUF)
    pygame.display.set_caption("Академия Сити — Тетрис")

    # FPS-ограничитель. clock.tick(60) возвращает мс с прошлого кадра.
    clock = pygame.time.Clock()

    # ── Загрузить ресурсы ──
    bg_surf = load_bg_surface()
    records_mgr = RecordsManager()
    music = MusicManager()

    # ── State machine ──
    # state — строка, обозначающая текущий экран
    # current_screen — объект-экран с методами handle_events/update/draw
    state = "splash"
    current_screen = SplashScreen(bg_surf)

    # Играть музыку меню (начинается со сплеша)
    music.play_menu()

    running = True

    while running:
        # ── 1. Получить события ──
        # pygame.event.get() собирает все события с прошлого кадра
        # В tkinter это делала mainloop() автоматически
        events = pygame.event.get()

        # Проверить кнопку «Закрыть окно»
        for event in events:
            if event.type == pygame.QUIT:
                running = False

        if not running:
            break

        # ── 2. Обработать события текущим экраном ──
        result = current_screen.handle_events(events)

        # ── 3. Обработать результат (смена состояния) ──
        if result is not None:
            if result == "quit":
                running = False
                break

            elif result == "menu":
                # Вернуться в меню
                state = "menu"
                current_screen = MenuScreen(bg_surf, records_mgr, music)
                music.play_menu()

            elif result == "splash":
                state = "splash"
                current_screen = SplashScreen(bg_surf)

            elif isinstance(result, dict) and result.get("state") == "game":
                # Запустить игру с параметрами из меню
                state = "game"
                current_screen = GameScreen(
                    cols=result["cols"],
                    rows=result["rows"],
                    esper_level=result["esper"],
                    records_mgr=records_mgr,
                    char_index=result.get("char_index", 0),
                )
                music.play_game()

            elif result == "splash":
                state = "splash"
                current_screen = SplashScreen(bg_surf)

            # Переход из сплеша в меню
            elif result == "menu" and state == "splash":
                state = "menu"
                current_screen = MenuScreen(bg_surf, records_mgr, music)
                music.play_menu()

        # ── 4. Обновить логику ──
        # dt — миллисекунды с прошлого кадра (delta time)
        # Используем его для обновления таймеров вместо win.after()
        dt = clock.get_time()  # сколько мс прошло (до tick())
        current_screen.update(dt)

        # ── 5. Нарисовать кадр ──
        current_screen.draw(screen)

        # ── 6. Показать кадр и ограничить FPS ──
        # pygame.display.flip() отображает нарисованный кадр
        # В tkinter это делалось автоматически
        pygame.display.flip()

        # clock.tick(60) ждёт нужное время чтобы поддерживать 60 FPS
        # и возвращает мс с прошлого вызова (мы используем clock.get_time() выше)
        clock.tick(60)

    # ── Завершение ──
    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
