"""The Django form components, published as one library."""

from citry import ComponentLibrary

from ..renderer import PREFIX
from .field import FormField
from .form import FormErrorSummary
from .formset import Formset, FormsetAdd, FormsetRemove
from .parts import (
    FormFieldGroup,
    FormFieldNotes,
    MaybeElement,
)

COMPONENTS = (
    FormField,
    Formset,
    FormsetAdd,
    FormsetRemove,
    FormErrorSummary,
    FormFieldGroup,
    FormFieldNotes,
    MaybeElement,
)


def _republished(component, prefix, override):
    """One component under `prefix`, with its sibling references following."""
    definition = override.get(component, component)
    changes = {"name": prefix + component.name.removeprefix(PREFIX)}
    template = definition.template
    if isinstance(template, str):
        changes["template"] = template.replace(f"<c-{PREFIX}", f"<c-{prefix}").replace(
            f"</c-{PREFIX}", f"</c-{prefix}"
        )
    return type(definition.__name__, (definition,), changes)


def library(*, prefix: str = PREFIX, override=None) -> ComponentLibrary:
    """The manifest, published under `prefix`, with components replaced."""
    override = override or {}
    return ComponentLibrary(
        name="citry-django-bootstrap",
        components=tuple(_republished(c, prefix, override) for c in COMPONENTS),
    )
