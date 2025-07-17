import tkinter as tk

from minesweeper.game.event_dispatcher import Events

def add_toolbar_buttons(parent_frame: tk.Widget, dispatcher):
    """Add toolbar buttons with modern styling"""

    # Create button container centered in info frame
    button_container = tk.Frame(parent_frame, bg='#FAFAFA')
    button_container.pack(side=tk.RIGHT, pady=15, padx=10)

    # Compact button style
    button_style = {
        'font': ('Segoe UI', 9, 'bold'),
        'relief': tk.FLAT,
        'bd': 0,
        'padx': 8,
        'pady': 6,
        'cursor': 'hand2'
    }

    # New Game button
    new_game_btn = tk.Button(
        button_container,
        text="🎮 New",
        bg='#27AE60',
        fg='white',
        activebackground='#229954',
        command=lambda: dispatcher.publish(Events.NEW_GAME),
        **button_style
    )
    new_game_btn.pack(side=tk.LEFT, padx=(0, 6))

    # Easy difficulty button
    easy_btn = tk.Button(
        button_container,
        text="E",
        bg='#3498DB',
        fg='white',
        activebackground='#2980B9',
        command=lambda: dispatcher.publish(Events.DIFFICULTY_CHANGED, {'width': 9, 'height': 9, 'mines': 10}),
        **button_style
    )
    easy_btn.pack(side=tk.LEFT, padx=(0, 2))

    # Medium difficulty button
    medium_btn = tk.Button(
        button_container,
        text="M",
        bg='#F39C12',
        fg='white',
        activebackground='#E67E22',
        command=lambda: dispatcher.publish(Events.DIFFICULTY_CHANGED, {'width': 16, 'height': 16, 'mines': 40}),
        **button_style
    )
    medium_btn.pack(side=tk.LEFT, padx=(0, 2))

    # Hard difficulty button
    hard_btn = tk.Button(
        button_container,
        text="H",
        bg='#E74C3C',
        fg='white',
        activebackground='#C0392B',
        command=lambda: dispatcher.publish(Events.DIFFICULTY_CHANGED, {'width': 30, 'height': 16, 'mines': 99}),
        **button_style
    )
    hard_btn.pack(side=tk.LEFT)

    return button_container