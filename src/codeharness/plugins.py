"""
Plugin system for CodeHarness.

Allows extending CodeHarness with custom tools and commands.
"""

import importlib.util
import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, List, Optional


class BasePlugin(ABC):
    """Base class for CodeHarness plugins."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique plugin name."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Plugin description."""
        pass

    @abstractmethod
    def get_tool_definitions(self) -> List[Dict]:
        """Return OpenAI-compatible tool definitions."""
        return []

    @abstractmethod
    def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """Execute a tool defined by this plugin."""
        pass

    def on_session_start(self, context: Dict[str, Any]) -> None:
        """Called when a new session starts."""
        pass

    def on_session_end(self, context: Dict[str, Any]) -> None:
        """Called when a session ends."""
        pass


class PluginManager:
    """Manages loading and executing CodeHarness plugins."""

    def __init__(self, plugin_dirs: Optional[List[str]] = None):
        self._plugins: Dict[str, BasePlugin] = {}
        self._plugin_dirs = [Path(d) for d in (plugin_dirs or [])]

    def load_plugin(self, plugin_path: str) -> bool:
        """Load a plugin from a Python file."""
        path = Path(plugin_path)
        if not path.exists():
            return False

        try:
            spec = importlib.util.spec_from_file_location(path.stem, path)
            if spec is None or spec.loader is None:
                return False

            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            # Find plugin classes
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if (isinstance(attr, type) and issubclass(attr, BasePlugin)
                        and attr is not BasePlugin):
                    plugin = attr()
                    self._plugins[plugin.name] = plugin
                    return True

            return False
        except Exception:
            return False

    def load_plugins_from_dir(self, directory: str) -> int:
        """Load all plugins from a directory."""
        dir_path = Path(directory)
        if not dir_path.exists():
            return 0

        count = 0
        for py_file in dir_path.glob("*.py"):
            if py_file.name.startswith("_"):
                continue
            if self.load_plugin(str(py_file)):
                count += 1
        return count

    def load_all(self) -> int:
        """Load plugins from all configured directories."""
        total = 0
        for dir_path in self._plugin_dirs:
            total += self.load_plugins_from_dir(str(dir_path))
        return total

    def get_plugin(self, name: str) -> Optional[BasePlugin]:
        """Get a plugin by name."""
        return self._plugins.get(name)

    def get_all_tool_definitions(self) -> List[Dict]:
        """Get tool definitions from all loaded plugins."""
        definitions = []
        for plugin in self._plugins.values():
            definitions.extend(plugin.get_tool_definitions())
        return definitions

    def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Optional[str]:
        """Execute a tool from any loaded plugin."""
        for plugin in self._plugins.values():
            tool_defs = plugin.get_tool_definitions()
            for tool_def in tool_defs:
                if tool_def.get("function", {}).get("name") == tool_name:
                    return plugin.execute_tool(tool_name, arguments)
        return None

    def list_plugins(self) -> List[Dict[str, str]]:
        """List all loaded plugins."""
        return [
            {"name": p.name, "description": p.description}
            for p in self._plugins.values()
        ]

    @property
    def plugin_count(self) -> int:
        return len(self._plugins)
