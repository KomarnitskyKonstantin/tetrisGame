"""
records.py — Таблица рекордов: хранение, ввод имени, отображение.

ОТЛИЧИЕ ОТ tkinter-версии:
  В tkinter-версии RecordsWindow и GameOverDialog были отдельными Toplevel-окнами.
  В pygame-версии они становятся «экранами» (классами с методами handle_events,
  update, draw), которые отображаются поверх игрового экрана в одном окне pygame.

  Также здесь реализован простой класс TextInput для ввода текста с клавиатуры —
  в tkinter это делал виджет tk.Entry автоматически.
"""
import json
import os
import pygame
from config import RECORDS_PATH, MAX_RECORDS, DEFAULT_RECORDS, SCREEN_W, SCREEN_H


# ══════════════════════════════════════
#  Менеджер рекордов (без изменений — чистая логика)
# ══════════════════════════════════════

class RecordsManager:
    """Загрузка, сохранение и управление таблицей рекордов."""

    def __init__(self):
        self.path = RECORDS_PATH
        self.data = self._load()

    def _load(self):
        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass
        # первый запуск — вписать дефолтные рекорды
        data = list(DEFAULT_RECORDS)
        self._save_data(data)
        return data

    def _save_data(self, data=None):
        if data is None:
            data = self.data
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except IOError:
            pass

    def _save(self):
        self._save_data()

    def is_highscore(self, score):
        if len(self.data) < MAX_RECORDS:
            return True
        return score > min(r["score"] for r in self.data)

    def get_record_score(self):
        """Вернуть лучший счёт."""
        if not self.data:
            return 100_000
        return max(r["score"] for r in self.data)

    def add(self, name, score, max_combo):
        self.data.append({"name": name, "score": score, "max_combo": max_combo})
        self.data.sort(key=lambda r: r["score"], reverse=True)
        self.data = self.data[:MAX_RECORDS]
        self._save()

    def get_all(self):
        return list(self.data)


# ══════════════════════════════════════
#  Вспомогательный класс: ввод текста
# ══════════════════════════════════════

class TextInput:
    """
    Простой виджет ввода текста для pygame.

    В tkinter за нас работал tk.Entry. В pygame такого виджета нет — нужно
    реализовать его самостоятельно: перехватывать события pygame.KEYDOWN
    и строить строку посимвольно.
    """

    def __init__(self, x, y, w, h, max_len=20, initial=""):
        # Прямоугольник поля ввода
        self.rect = pygame.Rect(x, y, w, h)
        self.text = initial       # текущий текст
        self.max_len = max_len    # максимальная длина
        self.active = True        # поле активно (показываем курсор)
        self._cursor_timer = 0    # таймер мигания курсора
        self._cursor_visible = True  # виден ли курсор сейчас

    def handle_event(self, event):
        """Обработать событие клавиатуры. Возвращает True если текст изменился."""
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_BACKSPACE:
                # Backspace — удалить последний символ
                self.text = self.text[:-1]
                return True
            elif event.key == pygame.K_DELETE:
                self.text = ""
                return True
            elif event.unicode and event.unicode.isprintable():
                # Обычный символ — добавить если не превышен лимит
                if len(self.text) < self.max_len:
                    self.text += event.unicode
                    return True
        return False

    def update(self, dt):
        """Обновить мигание курсора. dt — миллисекунды."""
        self._cursor_timer += dt
        if self._cursor_timer >= 500:  # мигаем каждые 500мс
            self._cursor_timer = 0
            self._cursor_visible = not self._cursor_visible

    def draw(self, screen, font):
        """Нарисовать поле ввода на экране."""
        # Фон поля
        pygame.draw.rect(screen, (26, 26, 62), self.rect)
        # Рамка (голубая если активно)
        border_color = (0, 212, 255) if self.active else (80, 80, 80)
        pygame.draw.rect(screen, border_color, self.rect, 2)

        # Текст + курсор
        display = self.text + ("|" if self.active and self._cursor_visible else "")
        surf = font.render(display, True, (255, 255, 255))
        # Центрируем текст по вертикали, отступ слева
        tx = self.rect.x + 8
        ty = self.rect.y + (self.rect.height - surf.get_height()) // 2
        screen.blit(surf, (tx, ty))

    def get(self):
        """Получить введённый текст."""
        return self.text.strip()


# ══════════════════════════════════════
#  Экран: Таблица рекордов (из меню)
# ══════════════════════════════════════

class RecordsScreen:
    """
    Полная таблица рекордов — показывается поверх основного экрана.

    В pygame-версии это не отдельное окно, а «слой» поверх текущего экрана.
    Метод draw() рисует полупрозрачный фон и таблицу.
    """

    def __init__(self, records_mgr):
        self.records_mgr = records_mgr
        self._records = records_mgr.get_all()

        # Шрифты pygame. pygame.font.SysFont() ищет системный шрифт по имени.
        # Второй параметр — размер в пикселях.
        self._font_title = pygame.font.SysFont("Georgia", 26, bold=True)
        self._font_header = pygame.font.SysFont("Consolas", 16, bold=True)
        self._font_row = pygame.font.SysFont("Consolas", 15)
        self._font_btn = pygame.font.SysFont("Arial", 18, bold=True)

        # Размеры панели таблицы
        pw, ph = 560, 420
        self._panel_rect = pygame.Rect(
            (SCREEN_W - pw) // 2,
            (SCREEN_H - ph) // 2,
            pw, ph
        )

        # Кнопка «Закрыть»
        bw, bh = 160, 44
        self._close_rect = pygame.Rect(
            (SCREEN_W - bw) // 2,
            self._panel_rect.bottom - 60,
            bw, bh
        )

    def handle_events(self, events):
        """
        Обрабатывает события. Возвращает None (остаться) или "close" (закрыть).
        """
        for event in events:
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
                return "close"
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self._close_rect.collidepoint(event.pos):
                    return "close"
        return None

    def draw(self, screen):
        """Нарисовать таблицу поверх текущего экрана."""
        # Полупрозрачное затемнение фона
        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))

        # Панель таблицы
        pygame.draw.rect(screen, (10, 10, 26), self._panel_rect, border_radius=12)
        pygame.draw.rect(screen, (0, 212, 255), self._panel_rect, 2, border_radius=12)

        # Заголовок
        title = self._font_title.render("ТАБЛИЦА РЕКОРДОВ", True, (255, 215, 0))
        screen.blit(title, (self._panel_rect.centerx - title.get_width() // 2,
                            self._panel_rect.y + 15))

        # Заголовки колонок
        headers = [("Место", 60), ("Имя", 160), ("Счёт", 320), ("Комбо", 460)]
        hy = self._panel_rect.y + 55
        for text, hx in headers:
            surf = self._font_header.render(text, True, (0, 212, 255))
            screen.blit(surf, (self._panel_rect.x + hx, hy))

        # Разделитель
        pygame.draw.line(screen, (0, 212, 255),
                         (self._panel_rect.x + 10, hy + 22),
                         (self._panel_rect.right - 10, hy + 22), 1)

        # Строки таблицы
        if not self._records:
            msg = self._font_row.render("Пока пусто — сыграй первую игру!", True, (102, 102, 102))
            screen.blit(msg, (self._panel_rect.centerx - msg.get_width() // 2,
                              self._panel_rect.y + 90))
        else:
            medals = {0: "1", 1: "2", 2: "3"}
            medal_colors = {0: (255, 215, 0), 1: (192, 192, 192), 2: (205, 127, 50)}
            for i, rec in enumerate(self._records):
                ry = hy + 30 + i * 28
                if ry > self._panel_rect.bottom - 75:
                    break  # не выходить за пределы панели
                row_bg = (26, 26, 62) if i % 2 == 0 else (22, 22, 58)
                row_rect = pygame.Rect(self._panel_rect.x + 5, ry - 3,
                                       self._panel_rect.width - 10, 26)
                pygame.draw.rect(screen, row_bg, row_rect)

                fg = medal_colors.get(i, (255, 255, 255))
                place = medals.get(i, str(i + 1))

                def _txt(text, color, col_x):
                    s = self._font_row.render(text, True, color)
                    screen.blit(s, (self._panel_rect.x + col_x, ry))

                _txt(place, fg, 60)
                _txt(rec["name"][:14], (255, 255, 255), 160)
                _txt(f"{rec['score']:,}", fg, 320)
                _txt(f"x{rec['max_combo']}", (255, 107, 107), 460)

        # Кнопка «Закрыть»
        btn_hover = self._close_rect.collidepoint(pygame.mouse.get_pos())
        btn_color = (46, 204, 113) if btn_hover else (39, 174, 96)
        pygame.draw.rect(screen, btn_color, self._close_rect, border_radius=8)
        btn_text = self._font_btn.render("Закрыть", True, (255, 255, 255))
        screen.blit(btn_text, (self._close_rect.centerx - btn_text.get_width() // 2,
                               self._close_rect.centery - btn_text.get_height() // 2))


# ══════════════════════════════════════
#  Экран: Game Over + ввод имени
# ══════════════════════════════════════

class GameOverScreen:
    """
    Экран «Конец игры» с итогами, вводом имени и таблицей рекордов.

    В tkinter-версии это был GameOverDialog — отдельное Toplevel-окно.
    В pygame-версии — это полноэкранный «слой» поверх замёрзшего игрового поля.

    Состояния экрана:
      "input"  — показываем итоги + поле ввода имени (если рекорд)
      "table"  — показываем таблицу рекордов + кнопку «В меню»
    """

    def __init__(self, records_mgr, score, max_combo):
        self.records_mgr = records_mgr
        self.score = score
        self.max_combo = max_combo
        self.is_record = records_mgr.is_highscore(score)

        # Определить начальное состояние
        if self.is_record:
            self._state = "input"
        else:
            self._state = "table"

        # Шрифты
        self._font_big = pygame.font.SysFont("Arial", 42, bold=True)
        self._font_title = pygame.font.SysFont("Georgia", 22, bold=True)
        self._font_med = pygame.font.SysFont("Consolas", 18, bold=True)
        self._font_sm = pygame.font.SysFont("Consolas", 15)
        self._font_btn = pygame.font.SysFont("Arial", 18, bold=True)
        self._font_input = pygame.font.SysFont("Consolas", 20)

        # Поле ввода имени (центр экрана)
        inp_w, inp_h = 280, 40
        self._name_input = TextInput(
            (SCREEN_W - inp_w) // 2,
            SCREEN_H // 2 + 10,
            inp_w, inp_h,
            max_len=20,
            initial="Эспер"
        )
        # При старте выделим весь текст (эквивалент select_range(0, "end"))
        self._name_input.text = "Эспер"

        # Кнопка «Сохранить» (в режиме ввода)
        bw, bh = 160, 40
        self._save_rect = pygame.Rect(
            (SCREEN_W - bw) // 2,
            SCREEN_H // 2 + 65,
            bw, bh
        )

        # Кнопка «В меню» (в режиме таблицы)
        self._menu_rect = pygame.Rect(
            (SCREEN_W - 180) // 2,
            SCREEN_H - 80,
            180, 44
        )

        self._saved = False  # имя уже сохранено?

    def handle_events(self, events):
        """
        Возвращает None (остаться) или "menu" (перейти в меню).
        """
        for event in events:
            if self._state == "input":
                # Передать событие в поле ввода
                self._name_input.handle_event(event)

                if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                    self._save_record()

                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self._save_rect.collidepoint(event.pos):
                        self._save_record()

            elif self._state == "table":
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    return "menu"
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self._menu_rect.collidepoint(event.pos):
                        return "menu"

        return None

    def _save_record(self):
        """Сохранить рекорд и перейти к таблице."""
        if self._saved:
            return
        name = self._name_input.get() or "Эспер"
        self.records_mgr.add(name[:20], self.score, self.max_combo)
        self._saved = True
        self._state = "table"

    def update(self, dt):
        """Обновить анимацию курсора поля ввода."""
        if self._state == "input":
            self._name_input.update(dt)

    def draw(self, screen):
        """Нарисовать экран Game Over."""
        # Полупрозрачное покрытие поверх игры
        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 10, 210))
        screen.blit(overlay, (0, 0))

        cy = 80  # текущая Y-позиция для рисования элементов

        # Заголовок
        go_surf = self._font_big.render("GAME OVER", True, (255, 255, 255))
        screen.blit(go_surf, (SCREEN_W // 2 - go_surf.get_width() // 2, cy))
        cy += go_surf.get_height() + 20

        # Блок с итогами
        stats_rect = pygame.Rect(SCREEN_W // 2 - 200, cy, 400, 90)
        pygame.draw.rect(screen, (18, 18, 46), stats_rect, border_radius=10)
        pygame.draw.rect(screen, (0, 212, 255), stats_rect, 1, border_radius=10)

        score_surf = self._font_med.render(f"Счёт: {self.score:,}", True, (255, 215, 0))
        screen.blit(score_surf, (SCREEN_W // 2 - score_surf.get_width() // 2, cy + 15))

        combo_surf = self._font_sm.render(f"Макс. комбо: x{self.max_combo}", True, (255, 107, 107))
        screen.blit(combo_surf, (SCREEN_W // 2 - combo_surf.get_width() // 2, cy + 50))
        cy += 110

        if self._state == "input":
            # Надпись «Новый рекорд!»
            rec_surf = self._font_title.render("Новый рекорд! Введите имя:", True, (255, 215, 0))
            screen.blit(rec_surf, (SCREEN_W // 2 - rec_surf.get_width() // 2, cy))
            cy += rec_surf.get_height() + 10

            # Поле ввода
            self._name_input.rect.y = cy
            self._name_input.draw(screen, self._font_input)
            cy += self._name_input.rect.height + 15

            # Кнопка «Сохранить»
            self._save_rect.y = cy
            hover = self._save_rect.collidepoint(pygame.mouse.get_pos())
            btn_color = (46, 204, 113) if hover else (39, 174, 96)
            pygame.draw.rect(screen, btn_color, self._save_rect, border_radius=8)
            save_txt = self._font_btn.render("Сохранить", True, (255, 255, 255))
            screen.blit(save_txt, (self._save_rect.centerx - save_txt.get_width() // 2,
                                   self._save_rect.centery - save_txt.get_height() // 2))

        elif self._state == "table":
            # Разделитель
            pygame.draw.line(screen, (255, 215, 0),
                             (SCREEN_W // 2 - 200, cy), (SCREEN_W // 2 + 200, cy), 1)
            cy += 10

            # Заголовок таблицы
            top_surf = self._font_title.render(f"ТОП-{MAX_RECORDS}", True, (255, 215, 0))
            screen.blit(top_surf, (SCREEN_W // 2 - top_surf.get_width() // 2, cy))
            cy += top_surf.get_height() + 8

            # Строки рекордов
            records = self.records_mgr.get_all()[:MAX_RECORDS]
            medals = {0: "1", 1: "2", 2: "3"}
            medal_colors = {0: (255, 215, 0), 1: (192, 192, 192), 2: (205, 127, 50)}

            for i, rec in enumerate(records):
                if cy > SCREEN_H - 120:
                    break
                # Подсветить текущий результат
                is_current = (rec["score"] == self.score and rec["max_combo"] == self.max_combo)
                row_bg = (26, 46, 26) if is_current else ((26, 26, 62) if i % 2 == 0 else (22, 22, 58))
                row_rect = pygame.Rect(SCREEN_W // 2 - 250, cy - 2, 500, 24)
                pygame.draw.rect(screen, row_bg, row_rect)

                fg = (0, 255, 136) if is_current else medal_colors.get(i, (255, 255, 255))
                place = medals.get(i, str(i + 1))

                row_font = self._font_sm
                px = SCREEN_W // 2 - 240
                # Место
                ps = row_font.render(place, True, fg)
                screen.blit(ps, (px, cy))
                # Имя
                ns = row_font.render(rec["name"][:14], True, (255, 255, 255))
                screen.blit(ns, (px + 40, cy))
                # Счёт
                ss = row_font.render(f"{rec['score']:,}", True, fg)
                screen.blit(ss, (px + 220, cy))
                # Комбо
                cs = row_font.render(f"x{rec['max_combo']}", True, (255, 107, 107))
                screen.blit(cs, (px + 360, cy))

                cy += 26

            # Кнопка «В меню»
            hover = self._menu_rect.collidepoint(pygame.mouse.get_pos())
            btn_color = (220, 70, 60) if hover else (192, 57, 43)
            pygame.draw.rect(screen, btn_color, self._menu_rect, border_radius=8)
            menu_txt = self._font_btn.render("В меню", True, (255, 255, 255))
            screen.blit(menu_txt, (self._menu_rect.centerx - menu_txt.get_width() // 2,
                                   self._menu_rect.centery - menu_txt.get_height() // 2))
