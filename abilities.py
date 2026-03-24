"""
abilities.py — Система способностей с прокачкой по уровню эспера.

СИСТЕМА ПРОКАЧКИ:
Каждая способность имеет словарь POWER_BY_LEVEL — что меняется на каждом уровне.
Метод get_power(level) возвращает параметры для текущего уровня.

КАК ДОБАВИТЬ НОВУЮ СПОСОБНОСТЬ:
1. Создай класс-наследник Ability
2. Определи POWER_BY_LEVEL с параметрами для каждого уровня
3. Используй self.get_power(game.esper_level) в activate/on_land
4. Добавь в CHAR_ABILITY_MAP
"""
from config import SZ, font_sc, sc, LINE_SCORES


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

    # ── прокачка: уровень → параметры ──
    # переопредели в наследнике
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

    def draw_piece(self, cv, x, y):
        cv.create_rectangle(x, y, x + SZ, y + SZ,
                            fill="#111111", outline=self.color_ready, width=2)
        cv.create_text(x + SZ // 2, y + SZ // 2,
                       text=self.icon, font=("Arial", max(8, SZ // 2)))


# ══════════════════════════════════════
#  Бомба (дефолтная способность)
# ══════════════════════════════════════

class BombAbility(Ability):
    """Бомба — очищает область вокруг точки приземления.
    Прокачка: радиус взрыва растёт с уровнем."""
    name = "Бомба"
    icon = "💣"
    color = "#ff8844"
    color_ready = "#ff4444"
    cost = 3000

    # radius: сколько клеток в каждую сторону от центра
    POWER_BY_LEVEL = {
        0: {"radius": 2},   # 4×4
        1: {"radius": 2},   # 4×4
        2: {"radius": 2},   # 5×5
        3: {"radius": 3},   # 6×6
        4: {"radius": 3},   # 6×6
        5: {"radius": 4},   # 8×8
    }

    def get_description(self, level):
        r = self.get_power(level).get("radius", 2)
        size = r * 2
        return f"Взрыв {size}×{size}"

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
    """Удар битой — уничтожает строки на выбор игрока.
    Прокачка: количество строк растёт с уровнем."""
    name = "Удар битой"
    icon = "🏏"
    color = "#e84393"
    color_ready = "#fd79a8"
    cost = 2500
    instant = True

    POWER_BY_LEVEL = {
        0: {"rows": 1},   # 1 строка
        1: {"rows": 1},   # 1 строка
        2: {"rows": 2},   # 2 строки
        3: {"rows": 2},   # 2 строки
        4: {"rows": 3},   # 3 строки
        5: {"rows": 3},   # 3 строки
    }

    def get_description(self, level):
        n = self.get_power(level).get("rows", 1)
        word = "строку" if n == 1 else ("строки" if n < 5 else "строк")
        return f"Уничтожает {n} {word}"

    def activate(self, game):
        power = self.get_power(game.esper_level)
        self._rows_to_select = power.get("rows", 1)
        self._selected_rows = []
        game.char_panel.play_swing_animation(
            callback=lambda: game.start_row_select(self)
        )

    def on_row_selected(self, game, row):
        """Вызывается при каждом клике на строку."""
        if not (0 <= row < game.rows):
            return
        if row in self._selected_rows:
            return  # уже выбрана

        self._selected_rows.append(row)

        if len(self._selected_rows) < self._rows_to_select:
            # нужно выбрать ещё — обновить отрисовку
            game.draw()
            return

        # все строки выбраны — уничтожить
        total_gained = 0
        for r in self._selected_rows:
            if 0 <= r < game.rows:
                game.board[r] = [None] * game.cols
                total_gained += LINE_SCORES.get(1, 100)

        game.score += total_gained
        game.abilities.add_charge(total_gained)
        game._collapse_empty()
        game._check_level_up()

        # цепная реакция
        full = [r for r in range(game.rows) if all(game.board[r])]
        if full:
            game.animating = True
            game.pending_full = full
            game.pending_lines = len(full)
            from animations import lightning_anim
            lightning_anim(game, full, 0)
            return
        game.update_hud()
        game.draw()

    def get_selected_rows(self):
        """Для отрисовки — какие строки уже выбраны."""
        return getattr(self, '_selected_rows', [])

    def get_rows_remaining(self):
        """Сколько ещё строк нужно выбрать."""
        total = getattr(self, '_rows_to_select', 1)
        selected = len(getattr(self, '_selected_rows', []))
        return max(0, total - selected)


# ══════════════════════════════════════
#  Разрушитель иллюзий (Тоума)
# ══════════════════════════════════════

class ImagineBreakerAbility(Ability):
    """Imagine Breaker — уничтожает все блоки одного цвета.
    Прокачка: количество цветов растёт с уровнем."""
    name = "Imagine Breaker"
    icon = "✋"
    color = "#6c5ce7"
    color_ready = "#a29bfe"
    cost = 3000
    instant = True

    POWER_BY_LEVEL = {
        0: {"colors": 1},   # 1 цвет
        1: {"colors": 1},   # 1 цвет
        2: {"colors": 2},   # 2 цвета
        3: {"colors": 2},   # 2 цвета
        4: {"colors": 3},   # 3 цвета
        5: {"colors": 3},   # 3 цвета
    }

    def get_description(self, level):
        n = self.get_power(level).get("colors", 1)
        if n == 1:
            return "Убирает 1 цвет с поля"
        return f"Убирает {n} цвета с поля"

    def activate(self, game):
        import random
        power = self.get_power(game.esper_level)
        num_colors = power.get("colors", 1)

        # найти все цвета на поле
        colors_on_board = set()
        for r in range(game.rows):
            for c in range(game.cols):
                if game.board[r][c]:
                    colors_on_board.add(game.board[r][c])

        if not colors_on_board:
            game.abilities.finish_instant()
            return

        # выбрать случайные цвета (до num_colors)
        chosen = random.sample(list(colors_on_board),
                               min(num_colors, len(colors_on_board)))

        # уничтожить все блоки этих цветов
        destroyed = 0
        for r in range(game.rows):
            for c in range(game.cols):
                if game.board[r][c] in chosen:
                    game.board[r][c] = None
                    destroyed += 1

        # очки: 10 за каждый уничтоженный блок
        gained = destroyed * 10
        game.score += gained
        game.abilities.add_charge(gained)
        game._collapse_empty()
        game._check_level_up()

        game.abilities.finish_instant()

        # цепная реакция
        full = [r for r in range(game.rows) if all(game.board[r])]
        if full:
            game.animating = True
            game.pending_full = full
            game.pending_lines = len(full)
            from animations import lightning_anim
            lightning_anim(game, full, 0)
            return
        game.update_hud()
        game.draw()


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
        """Описание с учётом текущего уровня."""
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

    def draw_piece(self, cv, x, y):
        if self.ability:
            self.ability.draw_piece(cv, x, y)

    def can_rotate(self):
        return self.ability.can_rotate if self.ability else False
