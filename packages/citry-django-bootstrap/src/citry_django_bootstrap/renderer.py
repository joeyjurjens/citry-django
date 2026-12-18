import copy
from pathlib import Path
from typing import ClassVar
from weakref import WeakKeyDictionary

from django.forms import BoundField
from django.forms.renderers import BaseRenderer, EngineMixin
from django.template.loaders import filesystem

from citry_django.backend import CitryTemplates
from citry_django.registry import get_citry_app

from .style import ChoiceStyle

TEMPLATES = Path(__file__).parent / "templates"

#: The prefix the templates are written with; `install(prefix=...)` changes it.
PREFIX = "bs-"

#: The prefix each Citry app was installed with, which the templates must follow.
PREFIXES: "WeakKeyDictionary[object, str]" = WeakKeyDictionary()


class Loader(filesystem.Loader):
    """Reads the shipped templates, naming components under the installed prefix."""

    def __init__(self, engine, dirs, prefix):
        super().__init__(engine, dirs)
        self.prefix = prefix

    def get_contents(self, origin):
        source = super().get_contents(origin)
        if self.prefix == PREFIX:
            return source
        return source.replace(f"<c-{PREFIX}", f"<c-{self.prefix}").replace(
            f"</c-{PREFIX}", f"</c-{self.prefix}"
        )


class BootstrapBoundField(BoundField):
    """Marks the widget `is-invalid` so Bootstrap shows the field's feedback."""

    def build_widget_attrs(self, attrs, widget=None):
        attrs = super().build_widget_attrs(attrs, widget)
        if self.errors:
            widget = widget or self.field.widget
            # Extra attrs replace the widget's own, so carry its classes over.
            classes = (attrs.get("class") or widget.attrs.get("class") or "").split()
            if "is-invalid" not in classes:
                classes.append("is-invalid")
            attrs["class"] = " ".join(classes)
        return attrs


class BootstrapFormRenderer(EngineMixin, BaseRenderer):
    """
    Django's form renderer, drawing with citry-bootstrap.

    Needs `citry_bootstrap.install(app)` on the project's Citry app. Ships its
    own copy of every Django form template.
    """

    backend = CitryTemplates
    form_template_name = "django/forms/div.html"
    formset_template_name = "django/forms/formsets/div.html"
    field_template_name = "django/forms/field.html"
    bound_field_class = BootstrapBoundField

    # One engine per prefix, shared by every renderer and `with_context` copy.
    _engines: ClassVar[dict] = {}

    #: Variables every widget template can read, set with `with_context`.
    extra_context: ClassVar[dict] = {}

    #: Defaults for `{{ form }}`; see `<c-bs-form>` for what they mean.
    layout = "stacked"
    size = None
    label_cols = 3

    def with_context(self, **context):
        """A copy whose widget templates also get `context`, such as a `choice_style`."""
        clone = copy.copy(self)
        clone.extra_context = {**self.extra_context, **context}
        return clone

    def render(self, template_name, context, request=None):
        context = {"choice_style": ChoiceStyle(), **self.extra_context, **context}
        return super().render(template_name, context, request=request)

    @property
    def prefix(self):
        """The prefix the Citry app was installed with."""
        return PREFIXES.get(get_citry_app(), PREFIX)

    @property
    def engine(self):
        engines = BootstrapFormRenderer._engines
        prefix = self.prefix
        if prefix not in engines:
            loader = (f"{__name__}.Loader", [str(TEMPLATES)], prefix)
            engines[prefix] = self.backend(
                {
                    "APP_DIRS": False,
                    "DIRS": [],
                    "NAME": "citry-bootstrap-forms",
                    "OPTIONS": {
                        "loaders": [
                            (
                                "django.template.loaders.cached.Loader",
                                [loader, "django.template.loaders.app_directories.Loader"],
                            )
                        ],
                    },
                }
            )
        return engines[prefix]
