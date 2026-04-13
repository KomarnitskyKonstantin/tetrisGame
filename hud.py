"""
hud.py — Игровой интерфейс: счёт, комбо, уровень эспера, полоска способности.

ОТЛИЧИЕ ОТ tkinter-версии:
  В tkinter HUD был набором виджетов (tk.Label, tk.Canvas, tk.Button), которые
  автоматически перерисовывались при изменении данных (.config()).

  В pygame нет виджетов — всё рисуется вручную на Surface каждый кадр.
  HUD.draw(screen) вызывается в game.draw() и рисует весь HUD с нуля.

  Кнопка способности — это просто прямоугольник pygame.Rect, клики по которому
  проверяются в game.handle_events().
"""
import pygame
from config import ESPER_LEVELS, SCREEN_W


class HUD:
    """
    Верхняя панель HUD: счёт, комбо, уровень эспера, полоска заряда способности.

    Занимает полосу y=0..55 в окне (полная ширина).
    """

    def __init__(self):
        # Шрифты pygame
        # SysFont(имя, размер, bold, italic) — ищет системный шрифт
        self._font_score = pygame.font.SysFont("Consolas", 18, bold=True)
        self._font_combo = pygame.font.SysFont("Consolas", 15, bold=True)
        self._font_esper = pygame.font.SysFont("Consolas", 14)
        self._font_ability = pygame.font.SysFont("Consolas", 12)
        self._font_btn = pygame.font.SysFont("Arial", 11, bold=True)
        self._font_pct = pygame.font.SysFont("Consolas", 12, bold=True)

        # Прямоугольник кнопки «АКТИВИРОВАТЬ» — будет доступен снаружи
        # для проверки кликов в game.handle_events()
        self.ability_btn_rect = pygame.Rect(0, 0, 1, 1)  # обновится в draw()

        # Прямоугольник всей HUD-полосы (для фона)
        self._bar_rect = pygame.Rect(0, 0, SCREEN_W, 55)

    def draw(self, screen, score, combo_lines, esper_level, ability, charge, ready,
             ability_desc=""):
        """
        Нарисовать HUD на экране.

        БЫЛО (tkinter): hud.update() обновлял виджеты через .config()
        СТАЛО (pygame): draw() рисует весь HUD с нуля каждый кадр

        Параметры:
          screen       — pygame.Surface (весь экран)
          score        — текущий счёт
          combo_lines  — текущее комбо
          esper_level  — уровень эспера
          ability      — объект Ability (способность)
          charge       — текущий заряд
          ready        — заряжена ли способность
          ability_desc — описание прокачки способности
        """
        # Фон HUD-полосы
        pygame.draw.rect(screen, (18, 18, 46), self._bar_rect)
        pygame.draw.line(screen, (0, 212, 255),
                         (0, 54), (SCREEN_W, 54), 1)

        # ── Счёт (слева) ──
        score_surf = self._font_score.render(f"Счёт: {score:,}", True, (255, 255, 255))
        screen.blit(score_surf, (15, 8))

        # ── Комбо (рядом со счётом) ──
        if combo_lines > 1:
            combo_surf = self._font_combo.render(f"COMBO x{combo_lines}", True, (255, 107, 107))
            screen.blit(combo_surf, (200, 12))

        # ── Уровень эспера (справа) ──
        lvl_info = ESPER_LEVELS.get(esper_level, {})
        esper_text = lvl_info.get("label", f"Lv.{esper_level}")
        esper_surf = self._font_esper.render(esper_text, True, (0, 212, 255))
        screen.blit(esper_surf, (SCREEN_W - esper_surf.get_width() - 15, 8))

        # ── Полоска заряда способности (нижняя часть HUD) ──
        if ability:
            cost = ability.cost
            icon = ability.icon
            name = ability.name
            color_str = ability.color_ready if ready else ability.color
            try:
                bar_color = pygame.Color(color_str)
            except Exception:
                bar_color = pygame.Color(255, 136, 68)

            # Название способности + описание
            desc = f" ({ability_desc})" if ability_desc else ""
            title_text = f"{icon} {name}{desc}:"
            title_color = bar_color if ready else (136, 136, 136)
            title_surf = self._font_ability.render(title_text, True, title_color)
            screen.blit(title_surf, (15, 33))

            # Полоска заряда
            bar_x = 15 + title_surf.get_width() + 8
            bar_y = 34
            bar_w = 200
            bar_h = 16
            # Фон полоски
            pygame.draw.rect(screen, (26, 26, 46), (bar_x, bar_y, bar_w, bar_h))

            # Заполненная часть
            pct = min(1.0, charge / cost) if cost > 0 else 0
            if pct > 0:
                fill_w = max(1, int(bar_w * pct))
                pygame.draw.rect(screen, bar_color, (bar_x, bar_y, fill_w, bar_h))

            # Рамка полоски
            pygame.draw.rect(screen, (51, 51, 51), (bar_x, bar_y, bar_w, bar_h), 1)

            # Процент заряда
            pct_text = f"{int(pct * 100)}%"
            pct_color = bar_color if ready else (136, 136, 136)
            pct_surf = self._font_pct.render(pct_text, True, pct_color)
            screen.blit(pct_surf, (bar_x + bar_w + 5, bar_y))

            # Кнопка «АКТИВИРОВАТЬ»
            btn_x = bar_x + bar_w + 50
            btn_y = 30
            btn_w = 130
            btn_h = 24

            if ready:
                btn_bg = (192, 57, 43)
                btn_fg = (255, 255, 255)
            else:
                btn_bg = (51, 51, 51)
                btn_fg = (85, 85, 85)

            self.ability_btn_rect = pygame.Rect(btn_x, btn_y, btn_w, btn_h)
            pygame.draw.rect(screen, btn_bg, self.ability_btn_rect, border_radius=4)
            btn_surf = self._font_btn.render("АКТИВИРОВАТЬ", True, btn_fg)
            screen.blit(btn_surf, (btn_x + btn_w // 2 - btn_surf.get_width() // 2,
                                   btn_y + btn_h // 2 - btn_surf.get_height() // 2))
