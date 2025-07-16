import logging
import tkinter as tk

logger = logging.getLogger(__name__)

class AIApiKey:
    def __init__(self, frame: tk.Frame):
        self._frame = frame
        self.api_entry = None
        self.show_api_var = None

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

        # API Key section
        api_subframe = tk.Frame(self._frame, bg='#FFFFFF')
        api_subframe.pack(fill=tk.X, pady=(0, 15))

        api_label = tk.Label(api_subframe, text="OpenAI API Key:", **label_style)
        api_label.pack(anchor=tk.W, pady=(0, 5))

        self.api_entry = tk.Entry(api_subframe, show="*", **entry_style)
        self.api_entry.pack(fill=tk.X, pady=(0, 8))

        # Show/Hide API key checkbox
        self.show_api_var = tk.BooleanVar()

        checkbox_frame = tk.Frame(api_subframe, bg='#FFFFFF')
        checkbox_frame.pack(anchor=tk.W)

        show_api_check = tk.Checkbutton(
            checkbox_frame,
            text="Show API key",
            variable=self.show_api_var,
            command=self._toggle_api_visibility,
            font=('Segoe UI', 9),
            bg='#FFFFFF',
            fg='#7F8C8D',
            activebackground='#FFFFFF',
            selectcolor='#FFFFFF'
        )
        show_api_check.pack(anchor=tk.W)

    def load(self, api_key):
        if self.api_entry:
            self.api_entry.delete(0, tk.END)
            self.api_entry.insert(0, api_key)

    def get_key(self) -> str:
        return self.api_entry.get().strip()

    def _toggle_api_visibility(self):
        logger.debug(f"Toggling API key visibility: {self.show_api_var.get()}")
        if self.show_api_var.get():
            self.api_entry.config(show="")
        else:
            self.api_entry.config(show="*")