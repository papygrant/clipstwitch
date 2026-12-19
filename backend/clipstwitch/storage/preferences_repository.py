"""Reads and writes the user preferences (workspace/preferences.json)."""

from pathlib import Path

from ..domain.preferences import StoragePreferences


class PreferencesRepository:
    def __init__(self, preferences_file: Path, defaults: StoragePreferences | None = None):
        self._preferences_file = preferences_file
        self._defaults = defaults or StoragePreferences()

    def get(self) -> StoragePreferences:
        if not self._preferences_file.is_file():
            return self._defaults
        return StoragePreferences.model_validate_json(self._preferences_file.read_text(encoding="utf-8"))

    def save(self, preferences: StoragePreferences) -> StoragePreferences:
        self._preferences_file.parent.mkdir(parents=True, exist_ok=True)
        self._preferences_file.write_text(preferences.model_dump_json(indent=2), encoding="utf-8")
        return preferences
