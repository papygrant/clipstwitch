"""Use cases of layout templates: save a project's settings as a template, reuse it on another clip."""

from ..domain.project import Project
from ..domain.templates import LayoutTemplate, TemplatePart, apply_template, template_from_project
from ..storage.project_repository import ProjectRepository
from ..storage.template_repository import TemplateRepository


class TemplateService:
    def __init__(self, templates: TemplateRepository, projects: ProjectRepository):
        self._templates = templates
        self._projects = projects

    def list_templates(self) -> list[LayoutTemplate]:
        return sorted(self._templates.list_all(), key=lambda template: template.name.lower())

    def create_from_project(
        self, project_id: str, name: str, parts: TemplatePart, scene_id: str | None = None
    ) -> LayoutTemplate:
        project = self._projects.get(project_id)
        return self._templates.save(template_from_project(project, name, parts, scene_id))

    def rename(self, template_id: str, name: str) -> LayoutTemplate:
        template = self._templates.get(template_id)
        return self._templates.save(
            LayoutTemplate.model_validate({**template.model_dump(), "name": name.strip()})
        )

    def delete(self, template_id: str) -> None:
        self._templates.delete(template_id)

    def apply_to_project(self, template_id: str, project_id: str) -> Project:
        template = self._templates.get(template_id)
        project = self._projects.get(project_id)
        return self._projects.save(apply_template(template, project))
