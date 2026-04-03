"""
main.py — Точка входа. Запускай: python main.py
"""
import tkinter as tk
from config import BG_PATH, sc
from splash import Splash
from menu import Menu
from game import Tetris
from records import RecordsManager
from sound import MusicManager


def load_bg_image(root):
    try:
        from PIL import Image, ImageTk
        img = Image.open(BG_PATH).resize((sc(1400), sc(600)), Image.LANCZOS)
        photo = ImageTk.PhotoImage(img)
        root._bg_photo = photo
        return photo
    except Exception:
        return None


class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Академия Сити — Тетрис")
        self.root.configure(bg="#0a0a1a")
        self.root.resizable(False, False)

        self.bg_photo = load_bg_image(self.root)
        self.records_mgr = RecordsManager()
        self.music = MusicManager()

        Splash(self.root, self.bg_photo, on_continue=self.show_menu)
        self.root.mainloop()

    def show_menu(self):
        self.music.play_menu()
        Menu(self.root, self.bg_photo,
             on_start=self.start_game,
             records_mgr=self.records_mgr,
             music=self.music)

    def start_game(self, cols, rows, esper_level, char_index=0):
        self.music.play_game()
        game_win = Tetris(self.root, cols, rows, esper_level, self.records_mgr, char_index)
        game_win.win.bind("<Destroy>", lambda e: self._on_game_close(e, game_win.win))

    def _on_game_close(self, event, win):
        if event.widget == win:
            self.music.play_menu()


if __name__ == "__main__":
    App()
