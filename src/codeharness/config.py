"""
Configuration management for CodeHarness.

Handles loading, validation, and access to configuration settings
from YAML config files and environment variables.
"""

import os
import json
from pathlib import Path
from typing import Any, Dict, Optional


DEFAULT_CONFIG = {
    "backend": "openai",
    "model": "gpt-4o-mini",
    "max_tokens": 4096,
    "temperature": 0.7,
    "system_prompt": "You are an expert coding assistant. Help the user write, debug, and improve code. Be concise and practical.",
    "cost_tracking": True,
    "session_dir": ".codeharness/sessions",
    "plugin_dir": ".codeharness/plugins",
    "context_max_files": 20,
    "context_max_file_size": 50000,
    "tools": {
        "file_read": True,
        "file_write": True,
        "shell_exec": True,
        "git_ops": True,
        "project_scan": True,
    },
    "backends": {
        "openai": {
            "api_key": "",
            "base_url": "https://api.openai.com/v1",
            "models": ["gpt-4o-mini", "gpt-4o", "gpt-4-turbo", "gpt-3.5-turbo"],
        },
        "anthropic": {
            "api_key": "",
            "base_url": "https://api.anthropic.com/v1",
            "models": ["claude-sonnet-4-20250514", "claude-haiku-4-20250414"],
        },
        "ollama": {
            "api_key": "",
            "base_url": "http://localhost:11434",
            "models": ["llama3", "codellama", "mistral", "deepseek-coder"],
        },
    },
}

# Approximate cost per 1K tokens (USD)
TOKEN_COSTS = {
    "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
    "gpt-4o": {"input": 0.005, "output": 0.015},
    "gpt-4-turbo": {"input": 0.01, "output": 0.03},
    "gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015},
    "claude-sonnet-4-20250514": {"input": 0.003, "output": 0.015},
    "claude-haiku-4-20250414": {"input": 0.00025, "output": 0.00125},
    "ollama": {"input": 0.0, "output": 0.0},
}


class Config:
    """Manages CodeHarness configuration."""

    def __init__(self, config_path: Optional[str] = None):
        self._data: Dict[str, Any] = {}
        self._config_path = config_path
        self._load()

    def _load(self) -> None:
        """Load configuration from file, merging with defaults."""
        self._data = dict(DEFAULT_CONFIG)

        # Try loading from specified path
        paths_to_try = []
        if self._config_path:
            paths_to_try.append(Path(self._config_path))

        # Try standard locations
        paths_to_try.extend([
            Path.cwd() / ".codeharness" / "config.json",
            Path.home() / ".codeharness" / "config.json",
        ])

        for path in paths_to_try:
            if path.exists():
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        user_config = json.load(f)
                    self._deep_merge(self._data, user_config)
                    self._config_path = str(path)
                    break
                except (json.JSONDecodeError, IOError):
                    continue

        # Override with environment variables
        self._load_env_overrides()

    def _deep_merge(self, base: Dict, override: Dict) -> None:
        """Deep merge override dict into base dict."""
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge(base[key], value)
            else:
                base[key] = value

    def _load_env_overrides(self) -> None:
        """Load configuration overrides from environment variables."""
        env_map = {
            "CODEHARNESS_BACKEND": ("backend", str),
            "CODEHARNESS_MODEL": ("model", str),
            "CODEHARNESS_MAX_TOKENS": ("max_tokens", int),
            "CODEHARNESS_TEMPERATURE": ("temperature", float),
            "OPENAI_API_KEY": ("backends.openai.api_key", str),
            "ANTHROPIC_API_KEY": ("backends.anthropic.api_key", str),
            "OLLAMA_BASE_URL": ("backends.ollama.base_url", str),
        }

        for env_var, (key_path, type_fn) in env_map.items():
            value = os.environ.get(env_var)
            if value is not None:
                try:
                    self._set_nested(key_path, type_fn(value))
                except (ValueError, TypeError):
                    pass

    def _set_nested(self, key_path: str, value: Any) -> None:
        """Set a nested configuration value using dot notation."""
        keys = key_path.split(".")
        current = self._data
        for key in keys[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]
        current[keys[-1]] = value

    def _get_nested(self, key_path: str, default: Any = None) -> Any:
        """Get a nested configuration value using dot notation."""
        keys = key_path.split(".")
        current = self._data
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return default
        return current

    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value."""
        return self._get_nested(key, default)

    def set(self, key: str, value: Any) -> None:
        """Set a configuration value."""
        self._set_nested(key, value)

    @property
    def backend(self) -> str:
        return self.get("backend", "openai")

    @property
    def model(self) -> str:
        return self.get("model", "gpt-4o-mini")

    @property
    def max_tokens(self) -> int:
        return self.get("max_tokens", 4096)

    @property
    def temperature(self) -> float:
        return self.get("temperature", 0.7)

    @property
    def system_prompt(self) -> str:
        return self.get("system_prompt", "")

    @property
    def api_key(self) -> str:
        return self.get(f"backends.{self.backend}.api_key", "")

    @property
    def base_url(self) -> str:
        return self.get(f"backends.{self.backend}.base_url", "")

    @property
    def available_models(self) -> list:
        return self.get(f"backends.{self.backend}.models", [])

    def get_token_cost(self, model: Optional[str] = None) -> Dict[str, float]:
        """Get token cost rates for a model."""
        model_name = model or self.model
        return TOKEN_COSTS.get(model_name, {"input": 0.0, "output": 0.0})

    def save(self, path: Optional[str] = None) -> None:
        """Save current configuration to a JSON file."""
        save_path = Path(path or self._config_path or Path.cwd() / ".codeharness" / "config.json")
        save_path.parent.mkdir(parents=True, exist_ok=True)

        # Remove sensitive keys for saving
        save_data = dict(self._data)
        for backend in save_data.get("backends", {}).values():
            if isinstance(backend, dict) and "api_key" in backend:
                key = backend["api_key"]
                if key and len(key) > 8:
                    backend["api_key"] = key[:4] + "..." + key[-4:]

        with open(save_path, "w", encoding="utf-8") as f:
            json.dump(save_data, f, indent=2, ensure_ascii=False)

    def to_dict(self) -> Dict[str, Any]:
        """Return configuration as a dictionary."""
        return dict(self._data)
