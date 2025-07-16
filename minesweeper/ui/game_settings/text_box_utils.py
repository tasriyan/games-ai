import tkinter as tk

def on_focus_in(widget, placeholder):
    """Handle entry focus in - remove placeholder text"""
    current_text, pos = _get_widget_text(widget)
    if current_text == placeholder:
        widget.delete(pos, tk.END)
        widget.config(fg='#2C3E50')  # Normal text color


def on_focus_out(widget, placeholder):
    """Handle entry focus out - add placeholder text if empty"""
    current_text, pos = _get_widget_text(widget)
    if not current_text:
        widget.insert(pos, placeholder)
        widget.config(fg='#95A5A6')  # Placeholder color

def fill(widget, text: str = '', placeholder: str = '') -> None:
    if len(text) > 0:
        _set_widget_text(widget, text)
        widget.config(foreground="black")
        widget.bind("<FocusIn>", lambda e: on_focus_in(widget, text))
        widget.bind("<FocusOut>", lambda e: on_focus_out(widget, text))
    else:
        _set_widget_text(widget, placeholder)
        widget.config(foreground="gray")
        widget.bind("<FocusIn>", lambda e: on_focus_in(widget, placeholder))
        widget.bind("<FocusOut>", lambda e: on_focus_out(widget, placeholder))

def _get_widget_text(widget) -> tuple:
    pos = 0
    if isinstance(widget, tk.Entry):
        current_text = widget.get().strip()
    else:
        pos = 1.0
        current_text = widget.get(1.0, tk.END).strip()

    return current_text, pos

def _set_widget_text(widget, text):
    if isinstance(widget, tk.Entry):
        widget.insert(0, text)
    else:
        widget.insert(1.0, text)