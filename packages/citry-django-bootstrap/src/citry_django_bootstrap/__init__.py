"""Render Django forms with citry-bootstrap components."""

from collections.abc import Mapping

import citry_bootstrap
from citry import Citry, LibraryInstallation

from .components import (
    COMPONENTS,
    FormErrorSummary,
    FormField,
    FormFieldGroup,
    FormFieldNotes,
    Formset,
    FormsetAdd,
    FormsetRemove,
    library,
)
from .components.form import Form
from .renderer import PREFIX, PREFIXES, BootstrapBoundField, BootstrapFormRenderer


def install(
    app: Citry, *, prefix: str = PREFIX, override: "Mapping[type, type] | None" = None
) -> LibraryInstallation:
    """
    Register citry-bootstrap and the Django form components on `app`.

    Takes what `citry_bootstrap.install` takes: `prefix` renames every component
    (`prefix="ui-"` gives `<c-ui-form>`) and `override` swaps one for your own
    subclass, from either library, which everything else then renders too.
    """
    override = dict(override or {})
    ours = {k: v for k, v in override.items() if k in COMPONENTS}
    others = {k: v for k, v in override.items() if k not in COMPONENTS}
    # `<c-bs-form>` is citry-bootstrap's; ours is its replacement.
    others[citry_bootstrap.Form] = others.pop(Form, Form)
    citry_bootstrap.install(app, prefix=prefix, override=others)
    PREFIXES[app] = prefix
    return app.register_library(library(prefix=prefix, override=ours))


__all__ = [
    "BootstrapBoundField",
    "BootstrapFormRenderer",
    "Form",
    "FormErrorSummary",
    "FormField",
    "FormFieldGroup",
    "FormFieldNotes",
    "Formset",
    "FormsetAdd",
    "FormsetRemove",
    "install",
]
