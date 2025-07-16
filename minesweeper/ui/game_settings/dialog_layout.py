import tkinter as tk
from tkinter import ttk
import logging

logger = logging.getLogger(__name__)

def _configure_styles():
    style = ttk.Style()

    style.configure(
        "Accent.TButton",
        font=('Segoe UI', 10, 'bold'),
        padding=(15, 8)
    )

    style.configure(
        "Modern.TLabelframe",
        relief='solid',
        borderwidth=1
    )

    style.configure(
        "Modern.TLabelframe.Label",
        font=('Segoe UI', 11, 'bold'),
        foreground='#2C3E50'
    )

def create_main_frame(dialog):
    logger.debug("Creating dialog main frame")

    dialog.configure(bg='#F8F9FA')

    main_frame = tk.Frame(dialog, bg='#F8F9FA', padx=25, pady=20)
    main_frame.pack(fill=tk.BOTH, expand=True)
    return main_frame

def create_player_frame(main_frame):
    player_frame = tk.Frame(main_frame, bg='#FFFFFF', relief='solid', bd=1)
    player_frame.pack(fill=tk.X, pady=(0, 20))

    header = tk.Frame(player_frame, bg='#3498DB', height=35)
    header.pack(fill=tk.X)
    header.pack_propagate(False)

    tk.Label(
        header,
        text="👤 Player Settings",
        font=('Segoe UI', 12, 'bold'),
        bg='#3498DB',
        fg='white'
    ).pack(anchor=tk.W, padx=15, pady=8)

    content = tk.Frame(player_frame, bg='#FFFFFF')
    content.pack(fill=tk.BOTH, expand=True, padx=20, pady=15)

    return content

def create_ai_frame(main_frame):
    ai_frame = tk.Frame(main_frame, bg='#FFFFFF', relief='solid', bd=1)
    ai_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 20))

    header = tk.Frame(ai_frame, bg='#E74C3C', height=35)
    header.pack(fill=tk.X)
    header.pack_propagate(False)

    tk.Label(
        header,
        text="🤖 AI Companion Settings",
        font=('Segoe UI', 12, 'bold'),
        bg='#E74C3C',
        fg='white'
    ).pack(anchor=tk.W, padx=15, pady=8)

    return ai_frame

def create_ai_config_frame(ai_frame):
    ai_config_frame = tk.Frame(ai_frame, bg='#FFFFFF')
    ai_config_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=15)
    return ai_config_frame

def create_button_frame(main_frame):
    button_frame = tk.Frame(main_frame, bg='#F8F9FA')
    button_frame.pack(fill=tk.X, pady=(10, 0))
    return button_frame

def create_main_title(main_frame):
    title_label = tk.Label(
        main_frame,
        text="🎮 Game Settings",
        font=('Segoe UI', 18, 'bold'),
        bg='#F8F9FA',
        fg='#2C3E50'
    )
    title_label.pack(pady=(0, 25))
