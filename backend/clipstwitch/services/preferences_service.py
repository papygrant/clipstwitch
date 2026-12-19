"""Reading and changing the user's preferences, with validation of the chosen folders."""

import os
from pathlib import Path

from ..domain.preferences import StoragePreferences
from ..storage.preferences_repository import PreferencesRepository


class InvalidFolderError(ValueError):
    pass


class PreferencesService:
    def __init__(self, repository: PreferencesRepository):
        self._repository = repository

    def get(self) -> StoragePreferences:
        return self._repository.get()

    def update(self, preferences: StoragePreferences) -> StoragePreferences:
        validated = StoragePreferences(
            sources_dir=_usable_folder(preferences.sources_dir, "clips horizontaux"),
            exports_dir=_usable_folder(preferences.exports_dir, "vidéos verticales"),
        )
        return self._repository.save(validated)

    def sources_dir(self) -> Path:
        return _usable_folder(self.get().sources_dir, "clips horizontaux")

    def exports_dir(self) -> Path:
        return _usable_folder(self.get().exports_dir, "vidéos verticales")


def _usable_folder(folder: Path, purpose: str) -> Path:
    """Create the folder if needed and check that we can write in it."""
    folder = folder.expanduser()
    if not folder.is_absolute():
        raise InvalidFolderError(
            f"Le dossier des {purpose} doit être un chemin complet (ex. D:\\Vidéos\\Clips)."
        )
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise InvalidFolderError(f"Impossible de créer le dossier des {purpose} : {error}") from error
    if not os.access(folder, os.W_OK):
        raise InvalidFolderError(f"Pas le droit d'écrire dans le dossier des {purpose} : {folder}")
    return folder
