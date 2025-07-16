import logging
import tkinter as tk

from business_logic.event_dispatcher import Events, EventDispatcher, Component

logger = logging.getLogger(__name__)

class CompanionSlider(Component):

    def __init__(self, parent_frame: tk.Widget, dispatcher: EventDispatcher, enabled: bool):
        super().__init__(dispatcher)

        self._frame = tk.Frame(parent_frame, bg='#FFFFFF')
        self._frame.pack(side=tk.RIGHT, anchor=tk.CENTER)

        self._dispatcher = dispatcher
        self.enabled = enabled

        self._create_ui()

    def _create_ui(self):
        toggle_container = tk.Frame(self._frame, bg='#FFFFFF')
        toggle_container.pack()

        label = tk.Label(
            toggle_container,
            text="AI Companion:",
            font=('Segoe UI', 11),
            bg='#FFFFFF',
            fg='#34495E'
        )
        label.pack(side=tk.LEFT, padx=(0, 12))

        # Canvas for custom toggle
        self.toggle_canvas = tk.Canvas(
            toggle_container,
            width=60,
            height=30,
            highlightthickness=0,
            bg='#FFFFFF'
        )
        self.toggle_canvas.pack(side=tk.LEFT)

        # Draw toggle switch
        self._draw_toggle()

        # Bind click event
        self.toggle_canvas.bind("<Button-1>", self._on_toggle_click)

    def _draw_toggle(self):
        self.toggle_canvas.delete("all")

        # Modern colors
        bg_color = "#4CAF50" if self.enabled else "#BDC3C7"
        circle_color = "#FFFFFF"
        shadow_color = "#E8E8E8"

        # Draw shadow
        self.toggle_canvas.create_oval(3, 3, 29, 29, fill=shadow_color, outline="")
        self.toggle_canvas.create_rectangle(16, 3, 46, 29, fill=shadow_color, outline="")
        self.toggle_canvas.create_oval(33, 3, 59, 29, fill=shadow_color, outline="")

        # Draw background rounded rectangle
        self.toggle_canvas.create_oval(2, 2, 28, 28, fill=bg_color, outline="")
        self.toggle_canvas.create_rectangle(15, 2, 45, 28, fill=bg_color, outline="")
        self.toggle_canvas.create_oval(32, 2, 58, 28, fill=bg_color, outline="")

        # Draw circle (slider)
        if self.enabled:
            # Right position (ON)
            self.toggle_canvas.create_oval(34, 4, 56, 26, fill=circle_color, outline="#E0E0E0", width=1)
        else:
            # Left position (OFF)
            self.toggle_canvas.create_oval(4, 4, 26, 26, fill=circle_color, outline="#E0E0E0", width=1)

    def _on_toggle_click(self, event):
        self.enabled = not self.enabled

        self._draw_toggle()
        if self.enabled:
            self._dispatcher.publish(Events.AI_ENABLED)
        else:
            self._dispatcher.publish(Events.AI_DISABLED)

        logger.debug(f"AI toggled: {'enabled' if self.enabled else 'disabled'}")

def add_companion_slider(root: tk.Tk, dispatcher, enabled) -> CompanionSlider:
    return CompanionSlider(root, dispatcher, enabled)