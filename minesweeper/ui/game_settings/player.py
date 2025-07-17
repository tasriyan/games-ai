import tkinter as tk

from minesweeper.ui.game_settings.text_box_utils import fill

class Player:
    def __init__(self, frame: tk.Frame):
        self._frame = frame
        self.player_name_text = None
        self.player_desc_text = None

    def add(self):
        label_style = {
            'font': ('Segoe UI', 10, 'bold'),
            'bg': '#FFFFFF',
            'fg': '#34495E'
        }

        entry_style = {
            'font': ('Segoe UI', 10),
            'relief': 'solid',
            'bd': 1,
            'bg': '#FFFFFF',
            'fg': '#2C3E50'
        }

        # Player name
        name_label = tk.Label(self._frame, text="Player Name:", **label_style)
        name_label.pack(anchor=tk.W, pady=(0, 5))

        self.player_name_text = tk.Entry(self._frame, **entry_style)
        self.player_name_text.pack(fill=tk.X, pady=(0, 15))

        # Player description
        desc_label = tk.Label(self._frame, text="Player Description:", **label_style)
        desc_label.pack(anchor=tk.W, pady=(0, 5))

        self.player_desc_text = tk.Entry(self._frame, **entry_style)
        self.player_desc_text.pack(fill=tk.X)

    def get_player(self) -> tuple:
        return self.player_name_text.get().strip(), self.player_desc_text.get().strip()

    def load(self, name, descr):
        fill(widget=self.player_name_text, text=name, placeholder="Player")
        fill(widget=self.player_desc_text, text=descr, placeholder="has acute nostalgia for old windows games...")