import logging
import tkinter as tk
from tkinter import ttk

from minesweeper.ui.game_settings.text_box_utils import fill

logger = logging.getLogger(__name__)


class AIPersona:
    def __init__(self, frame: tk.Frame, dialog=None):
        self._frame = frame
        self._dialog = dialog
        self.persona_var = tk.StringVar()
        self.persona_combo = None
        self.custom_frame = None
        self.custom_description_widget = None
        self._placeholder_text = """Luna, the drama queen husky
Luna loves to howl, and is a famous escape artist. 
When she's out and about, she always comes to my window first to say hi and then runs down the road, looking for other things to play with. She's fun, sweet, friendly, and very pretty."""

    def add(self, personas):
        label_style = {
            'font': ('Segoe UI', 10, 'bold'),
            'bg': '#FFFFFF',
            'fg': '#34495E'
        }

        # Persona section
        persona_subframe = tk.Frame(self._frame, bg='#FFFFFF')
        persona_subframe.pack(fill=tk.BOTH, expand=True)

        persona_label = tk.Label(persona_subframe, text="AI Persona:", **label_style)
        persona_label.pack(anchor=tk.W, pady=(0, 5))

        self.persona_var = tk.StringVar()

        # Create custom styled combobox
        style = ttk.Style()
        style.configure(
            "Persona.TCombobox",
            fieldbackground='#FFFFFF',
            background='#FFFFFF',
            borderwidth=1,
            relief='solid'
        )

        self.persona_combo = ttk.Combobox(
            persona_subframe,
            textvariable=self.persona_var,
            values=personas,
            state="readonly",
            font=('Segoe UI', 10),
            style="Persona.TCombobox"
        )
        self.persona_combo.pack(fill=tk.X, pady=(0, 15))
        self.persona_combo.bind("<<ComboboxSelected>>", self._on_persona_changed)

        # Custom persona frame (initially hidden)
        self.custom_frame = tk.Frame(persona_subframe, bg='#FFFFFF')

        custom_label = tk.Label(
            self.custom_frame,
            text="Custom Persona Description:",
            **label_style
        )
        custom_label.pack(anchor=tk.W, pady=(0, 5))

        # Create text widget for multi-line description
        entry_style = {
            'font': ('Segoe UI', 9),
            'relief': 'solid',
            'bd': 1,
            'bg': '#F8F9FA',
            'fg': '#2C3E50',
            'wrap': tk.WORD
        }

        # Multi-line text widget for persona description
        self.custom_description_widget = tk.Text(
            self.custom_frame,
            height=8,
            **entry_style
        )
        self.custom_description_widget.pack(fill=tk.X, pady=(0, 5))

        # Instructions label
        instructions = tk.Label(
            self.custom_frame,
            text="""💡 Describe your AI companion's personality, traits, and how they should behave. 
Put your companion name on the first line.
            """,
            font=('Segoe UI', 8),
            bg='#FFFFFF',
            fg='#7F8C8D'
        )
        instructions.pack(anchor=tk.W, pady=(5, 0))

    def load(self, personas, persona, custom_persona):
        fill(widget=self.custom_description_widget, text=custom_persona, placeholder=self._placeholder_text)

        if persona in personas:
            self.persona_var.set(persona)
            self.custom_frame.pack_forget()

            if self._dialog:
                self._resize_dialog(expanded=False)
        elif custom_persona or persona == "Custom...":
            self.persona_var.set("Custom...")
            self.custom_frame.pack(fill=tk.X, pady=(10, 0))

            if self._dialog:
                self._resize_dialog(expanded=True)
            # Load custom persona description if provided
            if isinstance(custom_persona, str) and custom_persona:
                self._clear_placeholder_and_set(custom_persona)
        else:
            self.persona_var.set('General friendly AI')
            self.custom_frame.pack_forget()

            if self._dialog:
                self._resize_dialog(expanded=False)

    def _clear_placeholder_and_set(self, value):
        """Clear placeholder text and set actual value"""
        self.custom_description_widget.delete(1.0, tk.END)
        self.custom_description_widget.insert(1.0, value)
        self.custom_description_widget.config(fg='#2C3E50')  # Normal text color

    def get_custom_persona(self) -> str:
        """Return custom persona description text"""
        if self.persona_var.get() != "Custom...":
            return ""

        content = self.custom_description_widget.get(1.0, tk.END).strip()

        # Check if content is placeholder text (by color or content match)
        if content == self._placeholder_text or self.custom_description_widget.cget('fg') == '#95A5A6':
            return ""

        return content

    def get_persona(self) -> str:
        return self.persona_var.get()

    def _on_persona_changed(self, event=None):
        """Handle persona selection change"""
        selected = self.persona_var.get()
        logger.debug(f"Persona selection changed to: {selected}")

        if selected == "Custom...":
            self.custom_frame.pack(fill=tk.X, pady=(10, 0))
            logger.debug("Custom persona frame displayed")
            # Expand dialog when custom frame is shown
            if self._dialog:
                self._resize_dialog(expanded=True)
        else:
            self.custom_frame.pack_forget()
            logger.debug("Custom persona frame hidden")
            # Shrink dialog when custom frame is hidden
            if self._dialog:
                self._resize_dialog(expanded=False)

    def _resize_dialog(self, expanded=True):
        """Resize the dialog to accommodate custom persona panel"""
        try:
            if expanded:
                # Expand dialog to fit custom persona content
                self._dialog.geometry("550x1050")  # Increased height for custom content
                logger.debug("Dialog expanded for custom persona")
            else:
                # Return to original size
                self._dialog.geometry("550x850")  # Original height
                logger.debug("Dialog returned to original size")

        except Exception as e:
            logger.error(f"Error resizing dialog: {e}")