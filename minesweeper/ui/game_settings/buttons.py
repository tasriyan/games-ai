import tkinter as tk

class SaveButtonWidget:
    def __init__(self, frame: tk.Frame):
        self._frame = frame

    def add(self, on_save):
        save_btn = tk.Button(
            self._frame,
            text="💾 Save Settings",
            command=on_save,
            font=('Segoe UI', 10, 'bold'),
            bg='#27AE60',
            fg='white',
            relief='flat',
            bd=0,
            padx=20,
            pady=10,
            cursor='hand2',
            activebackground='#229954'
        )
        save_btn.pack(side=tk.RIGHT)

class TestConnectionButtonWidget:
    def __init__(self, frame: tk.Frame):
        self._frame = frame

    def add(self, on_test_connection):
        test_btn = tk.Button(
            self._frame,
            text="🔗 Test Connection",
            command=on_test_connection,
            font=('Segoe UI', 9, 'bold'),
            bg='#3498DB',
            fg='white',
            relief='flat',
            bd=0,
            padx=15,
            pady=8,
            cursor='hand2',
            activebackground='#2980B9'
        )
        test_btn.pack(anchor=tk.W, pady=(15, 0))

class CancelButtonWidget:
    def __init__(self, frame: tk.Frame):
        self._frame = frame

    def add(self, on_cancel):
        cancel_btn = tk.Button(
            self._frame,
            text="❌ Cancel",
            command=on_cancel,
            font=('Segoe UI', 10),
            bg='#95A5A6',
            fg='white',
            relief='flat',
            bd=0,
            padx=20,
            pady=10,
            cursor='hand2',
            activebackground='#7F8C8D'
        )
        cancel_btn.pack(side=tk.RIGHT, padx=(10, 0))