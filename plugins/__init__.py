# plugins module

# Plugin system module, used to extend the functionality of Avalon AI Arena

from .base_plugin import BasePlugin
from .plugin_manager import PluginManager

__all__ = ["BasePlugin", "PluginManager"]
