"""Plugin loading and lifecycle management module."""

from src.main.plugin_manager.contracts import (
    LoadedPluginBundle,
    PluginCandidate,
    PluginEntryProtocol,
    PluginLoadFailure,
    PluginManifest,
    PluginRegistration,
    PluginSource,
    PluginValidationSnapshot,
    REQUIRED_PLUGIN_METHODS,
)
from src.main.plugin_manager.installer import PluginInstaller
from src.main.plugin_manager.loader import PluginLoader
from src.main.plugin_manager.registry import PluginRegistry
from src.main.plugin_manager.service import PluginManagerService
from src.main.plugin_manager.validator import validate_manifest, validate_plugin_instance

__all__ = [
    "REQUIRED_PLUGIN_METHODS",
    "PluginCandidate",
    "PluginSource",
    "PluginManifest",
    "PluginValidationSnapshot",
    "PluginRegistration",
    "PluginLoadFailure",
    "LoadedPluginBundle",
    "PluginEntryProtocol",
    "PluginLoader",
    "PluginRegistry",
    "PluginInstaller",
    "PluginManagerService",
    "validate_manifest",
    "validate_plugin_instance",
]
