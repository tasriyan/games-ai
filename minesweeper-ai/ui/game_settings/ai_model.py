import tkinter as tk
from tkinter import ttk
import logging

from business_logic.llm_config_manager import get_llm_config_manager

logger = logging.getLogger(__name__)


class AIModel:
    def __init__(self, frame: tk.Frame):
        self._frame = frame
        self._llm_config_manager = get_llm_config_manager()

        self.provider_var = tk.StringVar()
        self.model_var = tk.StringVar()

        logger.debug("AIModel widget initialized")

    def add(self):
        label_style = {
            'font': ('Segoe UI', 10, 'bold'),
            'bg': '#FFFFFF',
            'fg': '#34495E'
        }

        # Provider section
        provider_subframe = tk.Frame(self._frame, bg='#FFFFFF')
        provider_subframe.pack(fill=tk.X, pady=(0, 15))

        provider_label = tk.Label(provider_subframe, text="LLM Provider:", **label_style)
        provider_label.pack(anchor=tk.W, pady=(0, 5))

        # Create custom styled combobox for provider
        style = ttk.Style()
        style.configure(
            "Modern.TCombobox",
            fieldbackground='#FFFFFF',
            background='#FFFFFF',
            borderwidth=1,
            relief='solid'
        )

        # Get available providers
        self.provider_combo = ttk.Combobox(
            provider_subframe,
            textvariable=self.provider_var,
            values=[],
            state="readonly",
            font=('Segoe UI', 10),
            style="Modern.TCombobox"
        )
        # Bind provider selection change - ONLY use ComboboxSelected, remove trace
        self.provider_combo.bind('<<ComboboxSelected>>', self._on_provider_changed)
        self.provider_combo.pack(fill=tk.X)

        # Model section
        model_subframe = tk.Frame(self._frame, bg='#FFFFFF')
        model_subframe.pack(fill=tk.X, pady=(0, 15))

        model_label = tk.Label(model_subframe, text="Model:", **label_style)
        model_label.pack(anchor=tk.W, pady=(0, 5))

        self.model_combo = ttk.Combobox(
            model_subframe,
            textvariable=self.model_var,
            values=[],
            state="readonly",
            font=('Segoe UI', 10),
            style="Modern.TCombobox"
        )
        self.model_combo.pack(fill=tk.X)

        logger.debug("AIModel widgets added successfully")

    def _on_provider_changed(self, event):
        """Handle provider selection change"""
        try:
            selected = self.provider_var.get() #self.provider_combo.getvar("provider_var")
            if not selected:
                logger.warning("No provider name selected")
                return

            logger.debug(f"Provider changed to: {selected}")
            self._load_models(selected)

        except Exception as e:
            logger.error(f"Error handling provider change: {e}")

    def load(self, provider_name: str, model: str):
        logger.debug(f"Loading provider: {provider_name}, model: {model}")
        try:
            provider_names = self._llm_config_manager.get_provider_names()
            self.provider_combo['values'] = provider_names

            if provider_name == '':
                selected_provider = provider_names[0]
                logger.debug(f"Set selected provider to first provider: {selected_provider}")
            else:
                selected_provider = provider_name

            # self.provider_combo.setvar("provider_var", selected_provider)
            self.provider_var.set(selected_provider)

            self._load_models(selected_provider)

            if model != '':
                self.model_var.set(model)
                # self.model_combo.setvar("model_var", model)

        except Exception as e:
            logger.error(f"Error loading provider/model: {e}")

    def _load_models(self, provider_name: str):
        logger.debug(f"Loading models for provider: {provider_name}")

        models = self._llm_config_manager.get_models_for_provider(provider_name)
        self.model_combo['values'] = models

        if models:
            # self.model_combo.setvar("model_var", models[0])
            self.model_var.set(models[0])
            logger.debug(f"Set first model: {models[0]}")
        else:
            # self.model_combo.setvar("model_var", "")
            self.model_var.set('')
            logger.warning(f"No models available for provider: {provider_name}")

    def get_provider(self) -> str:
        """Get selected provider name"""
        try:
            provider_name = self.provider_var.get() #self.provider_combo.getvar("provider_var")
            logger.debug(f"Selected provider: {provider_name}")
            return provider_name
        except Exception as e:
            logger.error(f"Error getting provider: {e}")
            return ""

    def get_model(self) -> str:
        """Get selected model"""
        try:
            model = self.model_var.get() #self.model_combo.getvar("model_var")
            logger.debug(f"Selected model: {model}")
            return model
        except Exception as e:
            logger.error(f"Error getting model: {e}")
            return ""