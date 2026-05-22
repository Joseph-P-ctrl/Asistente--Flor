from app.plugins.base import Plugin


class PluginManager:
    def __init__(self) -> None:
        self._plugins: dict[str, Plugin] = {}

    def register(self, plugin: Plugin) -> None:
        self._plugins[plugin.name] = plugin

    def list_plugins(self) -> list[str]:
        return sorted(self._plugins.keys())


plugin_manager = PluginManager()
