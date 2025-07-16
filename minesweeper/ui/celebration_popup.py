import tkinter as tk
from tkinter import messagebox

import logging
from business_logic.event_dispatcher import Component, Events, EventDispatcher

logger = logging.getLogger(__name__)


class CelebrationPopup(Component):
    """
    AI-generated celebration popups
    Subscribes to: show-celebration
    """

    def __init__(self, parent_root: tk.Tk, dispatcher: EventDispatcher):
        super().__init__(dispatcher)
        self.parent_root = parent_root

        # Subscribe to celebration events
        self.subscribe(Events.SHOW_CELEBRATION, self._on_show_celebration)
        logger.info("Celebration popup initialized")

    def _on_show_celebration(self, event):
        """Show AI-generated celebration popup"""
        logger.info("🎉 SHOWING CELEBRATION POPUP")

        celebration_data = event.data

        try:
            # Create custom celebration window
            self._create_celebration_window(celebration_data)

        except Exception as e:
            logger.error(f"💥 Error showing celebration: {e}")
            # Fallback to simple message box
            messagebox.showinfo(
                celebration_data.get('title', 'Celebration!'),
                celebration_data.get('message', 'Great job!')
            )

    def _create_celebration_window(self, data: dict):
        """Create a custom styled celebration window"""
        logger.info(f"🎨 Creating celebration window with: {data}")

        # Create popup window
        popup = tk.Toplevel(self.parent_root)
        popup.title(data.get('title', 'Celebration!'))
        popup.geometry("450x250")
        popup.resizable(False, False)
        popup.configure(bg='#F8F9FA')

        # Center the window
        popup.transient(self.parent_root)
        popup.grab_set()  # Make it modal

        # Main frame with modern styling
        main_frame = tk.Frame(
            popup,
            bg='#FFFFFF',
            relief='solid',
            bd=1
        )
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        # Header with success color
        header_frame = tk.Frame(main_frame, bg='#27AE60', height=50)
        header_frame.pack(fill=tk.X)
        header_frame.pack_propagate(False)

        # Title label
        title_label = tk.Label(
            header_frame,
            text=data.get('title', '🏆 Congratulations!'),
            font=('Segoe UI', 16, 'bold'),
            bg='#27AE60',
            fg='white'
        )
        title_label.pack(expand=True)

        # Content area
        content_frame = tk.Frame(main_frame, bg='#FFFFFF')
        content_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        # Message label
        message_label = tk.Label(
            content_frame,
            text=data.get('message', 'Great job!'),
            font=('Segoe UI', 12),
            bg='#FFFFFF',
            fg='#2C3E50',
            wraplength=380,
            justify=tk.CENTER
        )
        message_label.pack(expand=True)

        # Button frame
        button_frame = tk.Frame(main_frame, bg='#FFFFFF')
        button_frame.pack(fill=tk.X, padx=20, pady=(0, 20))

        # OK button
        ok_button = tk.Button(
            button_frame,
            text="🎉 Awesome!",
            font=('Segoe UI', 11, 'bold'),
            bg='#3498DB',
            fg='white',
            relief='flat',
            bd=0,
            activebackground='#2980B9',
            command=popup.destroy,
            padx=25,
            pady=10,
            cursor='hand2'
        )
        ok_button.pack()

        # Center the window on screen
        popup.update_idletasks()
        x = (popup.winfo_screenwidth() // 2) - (popup.winfo_width() // 2)
        y = (popup.winfo_screenheight() // 2) - (popup.winfo_height() // 2)
        popup.geometry(f"+{x}+{y}")

        # Auto-close after 8 seconds
        popup.after(8000, popup.destroy)

        logger.info("✅ Celebration window created and displayed")


def add_celebration_popup(root: tk.Tk, dispatcher) -> CelebrationPopup:
    return CelebrationPopup(root, dispatcher)