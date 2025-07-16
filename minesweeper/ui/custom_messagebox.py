import tkinter as tk


class CustomMessageBox:
    @staticmethod
    def showinfo(title, message, parent=None, icon="ℹ️", bg_color="#f0f8ff", accent_color="#4CAF50"):
        return CustomMessageBox._show_custom_dialog(title, message, parent, icon, bg_color, accent_color, "info")

    @staticmethod
    def showwarning(title, message, parent=None, icon="⚠️", bg_color="#fff8dc", accent_color="#ff9800"):
        return CustomMessageBox._show_custom_dialog(title, message, parent, icon, bg_color, accent_color, "warning")

    @staticmethod
    def showerror(title, message, parent=None, icon="❌", bg_color="#ffe4e1", accent_color="#f44336"):
        return CustomMessageBox._show_custom_dialog(title, message, parent, icon, bg_color, accent_color, "error")

    @staticmethod
    def _show_custom_dialog(title, message, parent, icon, bg_color, accent_color, dialog_type):
        # Create dialog window
        dialog = tk.Toplevel(parent)
        dialog.title(title)
        dialog.geometry("400x250")
        dialog.resizable(False, False)
        dialog.configure(bg=bg_color)

        # Make it modal and properly parent it
        if parent:
            dialog.transient(parent)
            dialog.grab_set()

            # Center relative to parent window
            dialog.update_idletasks()
            parent_x = parent.winfo_x()
            parent_y = parent.winfo_y()
            parent_width = parent.winfo_width()
            parent_height = parent.winfo_height()

            dialog_width = dialog.winfo_width()
            dialog_height = dialog.winfo_height()

            x = parent_x + (parent_width - dialog_width) // 2
            y = parent_y + (parent_height - dialog_height) // 2

            dialog.geometry(f"+{x}+{y}")
        else:
            # Fallback to screen center if no parent
            dialog.grab_set()
            dialog.update_idletasks()
            x = (dialog.winfo_screenwidth() // 2) - (dialog.winfo_width() // 2)
            y = (dialog.winfo_screenheight() // 2) - (dialog.winfo_height() // 2)
            dialog.geometry(f"+{x}+{y}")

        # Ensure dialog stays on top
        dialog.lift()
        dialog.attributes('-topmost', True)
        dialog.after_idle(lambda: dialog.attributes('-topmost', False))

        # Main frame
        main_frame = tk.Frame(dialog, bg=bg_color, padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Icon and title frame
        title_frame = tk.Frame(main_frame, bg=bg_color)
        title_frame.pack(fill=tk.X, pady=(0, 15))

        # Icon label
        icon_label = tk.Label(
            title_frame,
            text=icon,
            font=("Segoe UI Emoji", 20),
            bg=bg_color,
            fg=accent_color
        )
        icon_label.pack(side=tk.LEFT, padx=(0, 10))

        # Title label
        title_label = tk.Label(
            title_frame,
            text=title,
            font=("Segoe UI", 14, "bold"),
            bg=bg_color,
            fg="#333333"
        )
        title_label.pack(side=tk.LEFT)

        # Message label
        message_label = tk.Label(
            main_frame,
            text=message,
            font=("Segoe UI", 10),
            bg=bg_color,
            fg="#555555",
            wraplength=350,
            justify=tk.LEFT
        )
        message_label.pack(pady=(0, 20), anchor=tk.W)

        # Button frame
        button_frame = tk.Frame(main_frame, bg=bg_color)
        button_frame.pack(anchor=tk.E)

        # OK button with custom styling
        ok_button = tk.Button(
            button_frame,
            text="OK",
            font=("Segoe UI", 10, "bold"),
            bg=accent_color,
            fg="white",
            activebackground=accent_color,
            activeforeground="white",
            relief=tk.FLAT,
            padx=20,
            pady=8,
            cursor="hand2",
            command=dialog.destroy
        )
        ok_button.pack()

        # Focus and key bindings
        ok_button.focus()
        dialog.bind('<Return>', lambda e: dialog.destroy())
        dialog.bind('<Escape>', lambda e: dialog.destroy())

        # Wait for dialog to close
        dialog.wait_window()