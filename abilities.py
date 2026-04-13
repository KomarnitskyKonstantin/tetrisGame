"""
abilities.py — Система способностей с прокачкой по уровню эспера.

ОТЛИЧИЕ ОТ tkinter-версии:
  Метод draw_piece() раньше принимал Canvas (cv) и рисовал через cv.create_rectangle().
  Теперь он принимает pygame.Surface (screen) и рисует через pygame.draw.rect().

  Это изменение нужно потому что pygame не использует Canvas — весь рисунок
  происходит непосредственно на Surface (поверхности).

СИСТЕМА ПРОКАЧКИ:
  Каждая способность имеет словарь POWER_BY_LEVEL — что меняется на каждом уровне.
  Метод get_power(level) возвращает параметры для текущего уровня.
"""
import pygame
from config import SZ, LINE_SCORES


class Ability:
    """Базовый интерфейс способности."""
    name = "???"
    icon = "?"
    color = "#ff8844"
    color_ready = "#ff4444"
    cost = 3000
    description = ""
    can_rotate = False
    piece_shape = [(0, 0)]
    instant = False

    POWER_BY_LEVEL = {
        0: {}, 1: {}, 2: {}, 3: {}, 4: {}, 5: {},
    }

    def get_power(self, level):
        """Получить параметры способности для данного уровня."""
        return self.POWER_BY_LEVEL.get(level, self.POWER_BY_LEVEL.get(0, {}))

    def get_description(self, level):
        """Описание способности с учётом уровня (для HUD)."""
        return self.description

    def activate(self, game):
        game.ability_active = True
        game.piece = list(self.piece_shape)
        game.color = "#111111"
        game.px, game.py = game.cols // 2, 0

    def on_land(self, game, cx, cy):
        pass

    def draw_piece(self, screen, x, y):
        """
        Нарисовать клетку способности на pygame-поверхности.

        БЫЛО (tkinter):
          cv.create_rectangle(x, y, x+SZ, y+SZ, fill="#111111", outline=self.color_ready)
          cv.create_text(x + SZ//2, y + SZ//2, text=self.icon)

        СТАЛО (pygame):
          pygame.draw.rect() рисует прямоугольник.
          Текст рисуем через pygame.font.
          Иконки (эмодзи) pygame не умеет рисовать стандартно — рисуем букву.
        """
        # Фон клетки
        pygame.draw.rect(screen, pygame.Color("#111111"),
                         (x, y, SZ, SZ))
        # Рамка цветом способности
        try:
            border_color = pygame.Color(self.color_ready)
        except Exception:
            border_color = pygame.Color(255, 68, 68)
        pygame.draw.rect(screen, border_color,
                         (x, y, SZ, SZ), 2)

        # Иконка (первый символ, т.к. pygame плохо рендерит эмодзи)
        try:
            font = pygame.font.SysFont("Arial", max(8, SZ // 2))
            # Используем первый ASCII-символ иконки или '?'
            icon_char = self.icon[0] if self.icon else "?"
            icon_surf = font.render(icon_char, True, (255, 255, 255))
            screen.blit(icon_surf, (x + SZ // 2 - icon_surf.get_width() // 2,
                                    y + SZ // 2 - icon_surf.get_height() // 2))
        except Exception:
            pass


# ══════════════════════════════════════
#  Бомба (дефолтная способность)
# ══════════════════════════════════════

class BombAbility(Ability):
    """Бомба — очищает область вокруг точки приземления."""
    name = "Бомба"
    icon = "B"
    color = "#ff8844"
    color_ready = "#ff4444"
    cost = 3000

    POWER_BY_LEVEL = {
        0: {"radius": 2},
        1: {"radius": 2},
        2: {"radius": 2},
        3: {"radius": 3},
        4: {"radius": 3},
        5: {"radius": 4},
    }

    def get_description(self, level):
        r = self.get_power(level).get("radius", 2)
        size = r * 2
        return f"Взрыв {size}x{size}"

    def on_land(self, game, cx, cy):
        r = self.get_power(game.esper_level).get("radius", 2)
        for dr in range(-r + 1, r + 1):
            for dc in range(-r + 1, r + 1):
                nr, nc = cy + dr, cx + dc
                if 0 <= nr < game.rows and 0 <= nc < game.cols:
                    game.board[nr][nc] = None


# ══════════════════════════════════════
#  Удар битой (Сатэн)
# ══════════════════════════════════════

class BatSwingAbility(Ability):
    """Удар битой — уничтожает строки на выбор игрока."""
    name = "Удар битой"
    icon = "S"
    color = "#e84393"
    color_ready = "#fd79a8"
    cost = 2500
    instant = True

    POWER_BY_LEVEL = {
        0: {"rows": 1},
        1: {"rows": 2},
        2: {"rows": 3},
        3: {"rows": 4},
        4: {"rows": 5},
        5: {"rows": 6},
    }

    def get_description(self, level):
        n = self.get_power(level).get("rows", 1)
        word = "строку" if n == 1 else ("строки" if n < 5 else "строк")
        return f"Уничтожает {n} {word}"

    def activate(self, game):
        power = self.get_power(game.esper_level)
        self._rows_to_select = power.get("rows", 1)
        self._selected_rows = []
        # В pygame-версии: play_swing_animation запускает анимацию через update(),
        # а не через after(). Callback будет вызван когда анимация закончится.
        game.swing_playing = True
        game.char_panel.play_swing_animation(
            callback=lambda: game.start_row_select(self)
        )

    def on_row_selected(self, game, row):
        """Вызывается при каждом клике на строку."""
        if not (0 <= row < game.rows):
            return
        if row in self._selected_rows:
            return

        self._selected_rows.append(row)

        if len(self._selected_rows) < self._rows_to_select:
            return  # ждём следующего клика

        # Все строки выбраны — уничтожить
        total_gained = 0
        for r in self._selected_rows:
            if 0 <= r < game.rows:
                game.board[r] = [None] * game.cols
                total_gained += LINE_SCORES.get(1, 100)

        game.score += total_gained
        game.abilities.add_charge(total_gained)
        game._collapse_empty()
        game._check_boss_trigger()

        # Цепная реакция
        full = [r for r in range(game.rows) if all(game.board[r])]
        if full:
            game.animating = True
            game.pending_full = full
            game.pending_lines = len(full)
            game.anim_rows = full
            game.anim_frame = 0
            game.anim_timer = 0
            return
        game.draw_flag = True

    def get_selected_rows(self):
        return getattr(self, '_selected_rows', [])

    def get_rows_remaining(self):
        total = getattr(self, '_rows_to_select', 1)
        selected = len(getattr(self, '_selected_rows', []))
        return max(0, total - selected)


# ══════════════════════════════════════
#  Разрушитель иллюзий (Тоума)
# ══════════════════════════════════════

class ImagineBreakerAbility(Ability):
    """Imagine Breaker — уничтожает все блоки одного цвета."""
    name = "Imagine Breaker"
    icon = "I"
    color = "#6c5ce7"
    color_ready = "#a29bfe"
    cost = 3000
    instant = True

    POWER_BY_LEVEL = {
        0: {"colors": 1},
        1: {"colors": 1},
        2: {"colors": 2},
        3: {"colors": 2},
        4: {"colors": 3},
        5: {"colors": 3},
    }

    def get_description(self, level):
        n = self.get_power(level).get("colors", 1)
        if n == 1:
            return "Убирает 1 цвет с поля"
        return f"Убирает {n} цвета с поля"

    def activate(self, game):
        """Переводит игру в режим выбора цвета."""
        power = self.get_power(game.esper_level)
        self._colors_to_select = power.get("colors", 1)
        self._selected_colors = []
        game.start_color_select(self)

    def on_color_selected(self, game, color):
        """Вызывается когда игрок кликнул на блок."""
        if color in self._selected_colors:
            return
        self._selected_colors.append(color)

        if len(self._selected_colors) < self._colors_to_select:
            game.start_color_select(self)
            return

        # Все цвета выбраны — уничтожить
        destroyed = 0
        for r in range(game.rows):
            for c in range(game.cols):
                if game.board[r][c] in self._selected_colors:
                    game.board[r][c] = None
                    destroyed += 1

        gained = destroyed * 10
        game.score += gained
        game.abilities.add_charge(gained)
        game._collapse_empty()
        game._check_boss_trigger()

        # Цепная реакция
        full = [r for r in range(game.rows) if all(game.board[r])]
        if full:
            game.animating = True
            game.pending_full = full
            game.pending_lines = len(full)
            game.anim_rows = full
            game.anim_frame = 0
            game.anim_timer = 0
            return
        game.draw_flag = True


# ══════════════════════════════════════
#  Реестр способностей
# ══════════════════════════════════════

ABILITY_MAP = {
    0: BombAbility,
    1: BombAbility,
    2: BombAbility,
    3: BombAbility,
    4: BombAbility,
    5: BombAbility,
}

CHAR_ABILITY_MAP = {
    "saten": BatSwingAbility,
    "touma": ImagineBreakerAbility,
}


# ══════════════════════════════════════
#  Менеджер
# ══════════════════════════════════════

class AbilityManager:
    def __init__(self, esper_level, char_file=""):
        self.charge = 0
        self.ready = False
        self.active = False
        self.ability = None
        self.char_file = char_file
        self.esper_level = esper_level
        self.set_level(esper_level)

    @property
    def cost(self):
        return self.ability.cost if self.ability else 3000

    def set_level(self, level):
        self.esper_level = level
        if self.char_file in CHAR_ABILITY_MAP:
            cls = CHAR_ABILITY_MAP[self.char_file]
        else:
            cls = ABILITY_MAP.get(level, BombAbility)
        if self.ability is None or type(self.ability) is not cls:
            self.ability = cls()

    def get_description(self):
        if self.ability:
            return self.ability.get_description(self.esper_level)
        return ""

    def add_charge(self, points):
        if self.ready or self.active:
            return
        self.charge += points
        if self.charge >= self.cost:
            self.charge = self.cost
            self.ready = True

    def try_activate(self, game):
        if not self.ready or self.active or not game.running:
            return False
        self.ready = False
        self.charge = 0
        self.active = True
        self.ability.activate(game)
        return True

    def finish_instant(self):
        self.active = False

    def on_land(self, game, cx, cy):
        if not self.active:
            return
        self.ability.on_land(game, cx, cy)
        self.active = False

    def draw_piece(self, screen, x, y):
        """
        Нарисовать клетку способности.
        БЫЛО: draw_piece(cv, x, y) — cv это tkinter Canvas
        СТАЛО: draw_piece(screen, x, y) — screen это pygame.Surface
        """
        if self.ability:
            self.ability.draw_piece(screen, x, y)

    def can_rotate(self):
        return self.ability.can_rotate if self.ability else False
