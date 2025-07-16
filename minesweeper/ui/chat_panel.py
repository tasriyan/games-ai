import tkinter as tk
from tkinter import scrolledtext
from datetime import datetime

from business_logic.game_config_manager import get_game_config_manager
from business_logic.event_dispatcher import Component, Events, EventDispatcher


class ChatPanel(Component):
    """
    Simple chat panel for user ↔ AI communication
    Publishes: user-wrote-something
    Subscribes to: ai-wrote-something
    """

    def __init__(self, parent_frame: tk.Widget, dispatcher: EventDispatcher, enabled: bool):
        super().__init__(dispatcher)

        self._game_config_manager = get_game_config_manager()
        self._companion = self._game_config_manager.get_persona()

        self.container = tk.Frame(parent_frame, bg='#F5F5F5')
        self.frame = tk.Frame(self.container, width=380, bg='#FFFFFF', relief=tk.RIDGE, bd=1)
        self.frame.pack(fill=tk.BOTH, expand=True, padx=(10, 0), pady=10)
        self.frame.pack_propagate(False)

        self._frame_visibility(switch="on" if enabled else "off")

        self.subscribe(Events.AI_WROTE_SOMETHING, self._on_ai_message)
        self.subscribe(Events.AI_ENABLED, lambda e: self._frame_visibility(switch="on"))
        self.subscribe(Events.AI_DISABLED, lambda e: self._frame_visibility(switch="off"))
        self.subscribe(Events.NEW_AI_CONFIG, self._on_new_ai_config)
        self._create_ui()

    def _create_ui(self):
        # Header
        header = tk.Label(
            self.frame,
            text="🤖 Chat with AI Friend",
            font=('Segoe UI', 12, 'bold'),
            bg='#FFFFFF',
            fg='#2C3E50'
        )
        header.pack(fill=tk.X, pady=(15, 10), padx=15)

        # Chat display
        self.chat_display = scrolledtext.ScrolledText(
            self.frame,
            width=40,
            height=20,
            wrap=tk.WORD,
            state=tk.DISABLED,
            font=('Segoe UI', 10),
            bg='#F8F9FA',
            fg='#2C3E50',
            relief=tk.FLAT,
            bd=0
        )
        self.chat_display.pack(fill=tk.BOTH, expand=True, pady=(0, 10), padx=15)

        # Input area
        input_frame = tk.Frame(self.frame, bg='#FFFFFF')
        input_frame.pack(fill=tk.X, padx=15, pady=(0, 15))

        self.input_entry = tk.Entry(
            input_frame,
            font=('Segoe UI', 10),
            bg='#FFFFFF',
            fg='#2C3E50',
            relief=tk.SOLID,
            bd=1
        )
        self.input_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        self.input_entry.bind('<Return>', self._on_send_message)

        send_btn = tk.Button(
            input_frame,
            text="Send",
            command=self._on_send_message,
            bg='#3498DB',
            fg='white',
            font=('Segoe UI', 9, 'bold'),
            relief=tk.FLAT,
            bd=0,
            padx=15,
            activebackground='#2980B9'
        )
        send_btn.pack(side=tk.RIGHT)

        # Welcome message
        self._add_message(self._companion, self._game_config_manager.get_greeting_message())

    def _on_send_message(self, event=None):
        message = self.input_entry.get().strip()
        if not message:
            return

        # Clear input
        self.input_entry.delete(0, tk.END)

        # Display user message
        self._add_message("You", message)

        # Publish event for AI to handle
        self.publish(Events.USER_WROTE_SOMETHING, {'message': message})

    def _on_ai_message(self, event):
        message = event.data.get('message', '')
        self._add_message(self._companion, message)

    def _add_message(self, sender: str, message: str):
        self.chat_display.config(state=tk.NORMAL)

        timestamp = datetime.now().strftime("%H:%M")

        # Color coding
        if sender == "You":
            color = "#3498DB"  # Blue
        else:
            color = "#27AE60"  # Green

        # Add message
        self.chat_display.insert(tk.END, f"[{timestamp}] ", "#7F8C8D")
        self.chat_display.insert(tk.END, f"{sender}: {message}\n", color)

        # Configure colors
        self.chat_display.tag_configure("#7F8C8D", foreground="#7F8C8D")
        self.chat_display.tag_configure("#3498DB", foreground="#3498DB", font=('Segoe UI', 10, 'bold'))
        self.chat_display.tag_configure("#27AE60", foreground="#27AE60", font=('Segoe UI', 10, 'bold'))

        self.chat_display.config(state=tk.DISABLED)
        self.chat_display.see(tk.END)

    def _frame_visibility(self, switch: str):
        if switch == "on":
            self.container.pack(side=tk.RIGHT, fill=tk.Y)
        else:
            self.container.pack_forget()

    def _on_new_ai_config(self, event):
        if self._companion != event.data["persona"]:
            self._companion = event.data["persona"]
            self._add_message(self._companion, self._game_config_manager.get_greeting_message())

def add_chat_panel(root: tk.Tk, dispatcher, enabled: bool) -> ChatPanel:
    return ChatPanel(root, dispatcher, enabled)