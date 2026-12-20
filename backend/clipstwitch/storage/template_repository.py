"""Saves the user's layout templates in workspace/templates.json."""

import threading
from pathlib import Path

from pydantic import TypeAdapter

from ..domain.templates import LayoutTemplate

_TEMPLATE_LIST = TypeAdapter(list[LayoutTemplate])


class TemplateNotFoundError(LookupError):
    def __init__(self, template_id: str):
        super().__init__(f"Modèle introuvable : {template_id}")
        self.template_id = template_id


class TemplateRepository:
    def __init__(self, templates_file: Path):
        self._templates_file = templates_file
        self._lock = threading.Lock()

    def list_all(self) -> list[LayoutTemplate]:
        if not self._templates_file.is_file():
            return []
        return _TEMPLATE_LIST.validate_json(self._templates_file.read_bytes())

    def get(self, template_id: str) -> LayoutTemplate:
        template = next((template for template in self.list_all() if template.id == template_id), None)
        if template is None:
            raise TemplateNotFoundError(template_id)
        return template

    def save(self, template: LayoutTemplate) -> LayoutTemplate:
        """Add the template, or replace the one with the same id."""
        with self._lock:
            others = [existing for existing in self.list_all() if existing.id != template.id]
            self._write([*others, template])
        return template

    def delete(self, template_id: str) -> None:
        with self._lock:
            templates = self.list_all()
            if all(template.id != template_id for template in templates):
                raise TemplateNotFoundError(template_id)
            self._write([template for template in templates if template.id != template_id])

    def _write(self, templates: list[LayoutTemplate]) -> None:
        self._templates_file.parent.mkdir(parents=True, exist_ok=True)
        temporary_file = self._templates_file.with_suffix(".tmp")
        temporary_file.write_bytes(_TEMPLATE_LIST.dump_json(templates, indent=2))
        temporary_file.replace(self._templates_file)
