import tkinter as tk
import time
from business_logic.event_dispatcher import Component, Events, EventDispatcher


class ProgressPanel(Component):
    """
    Progress display - shows mines remaining and timer
    Subscribes to: flag-planted, new-game, difficulty-changed, game-won, game-lost
    """

    def __init__(self, parent_frame: tk.Widget, dispatcher: EventDispatcher):
        super().__init__(dispatcher)

        container = tk.Frame(parent_frame, bg='#FAFAFA')
        container.pack(side=tk.LEFT, expand=True)

        self.frame = tk.Frame(container, bg='#FAFAFA')
        self.frame.pack()

        # State
        self.mines_remaining = 40
        self.start_time = None
        self.game_over = False

        # Compact label styling
        label_style = {
            'font': ('Segoe UI', 10, 'bold'),
            'bg': '#FAFAFA',
            'fg': '#2C3E50',
            'padx': 15
        }

        # UI elements
        self.mines_label = tk.Label(
            self.frame,
            text=f"💣 Mines: {self.mines_remaining}",
            **label_style
        )
        self.mines_label.pack(side=tk.LEFT)

        self.time_label = tk.Label(
            self.frame,
            text="⏱️ Time: 00:00",
            **label_style
        )
        self.time_label.pack(side=tk.LEFT)

        # Subscribe to events
        self.subscribe(Events.FLAG_PLANTED, self._on_flag_planted)
        self.subscribe(Events.GAME_READY, self._on_game_ready)
        self.subscribe(Events.DIFFICULTY_CHANGED, self._on_difficulty_changed)
        self.subscribe(Events.FIRST_CLICK, self._on_first_click)
        self.subscribe(Events.GAME_WON, self._on_game_over)
        self.subscribe(Events.GAME_LOST, self._on_game_over)

        # Start timer
        self._update_timer()

    def _on_flag_planted(self, event):
        if event.data['flagged']:
            self.mines_remaining -= 1
        elif event.data['unflagged']:
            self.mines_remaining += 1

        self.mines_label.config(text=f"💣 Mines: {self.mines_remaining}")

    def _on_game_ready(self, event):
        """Handle new game"""
        self.mines_remaining = event.data['mines']
        self.mines_label.config(text=f"💣 Mines: {self.mines_remaining}")
        self.start_time = None
        self.game_over = False
        self.time_label.config(text="⏱️ Time: 00:00")

    def _on_difficulty_changed(self, event):
        self.mines_remaining = event.data['mines']
        self.mines_label.config(text=f"💣 Mines: {self.mines_remaining}")
        self.start_time = None
        self.game_over = False
        self.time_label.config(text="⏱️ Time: 00:00")

    def _on_first_click(self, event):
        """Start timer on first click"""
        self.start_time = time.time()

    def _on_game_over(self, event):
        """Stop timer on game over"""
        self.game_over = True

    def _update_timer(self):
        if not self.game_over and self.start_time:
            elapsed = int(time.time() - self.start_time)
            minutes = elapsed // 60
            seconds = elapsed % 60
            self.time_label.config(text=f"⏱️ Time: {minutes:02d}:{seconds:02d}")

        # Schedule next update
        self.frame.after(1000, self._update_timer)

def add_progress_panel(root: tk.Tk, dispatcher) -> ProgressPanel:
    return ProgressPanel(root, dispatcher)