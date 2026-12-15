"""Rendering a bound field's widget."""

from django import forms
from django.utils.safestring import mark_safe

from .renderer import BootstrapFormRenderer
from .style import ChoiceStyle

# Widgets are always drawn with the Bootstrap renderer, whatever `FORM_RENDERER` is,
# so the components work in a project that never set it.
_renderer = BootstrapFormRenderer()


def render_widget(
    bf: forms.BoundField, attrs: dict | None = None, choices: ChoiceStyle | None = None
) -> str:
    """
    The bound field's widget, as the Bootstrap renderer draws it.

    `attrs` are added to the widget's own, and `choices` styles a group of
    radios or checkboxes.
    """
    widget = bf.field.widget
    if bf.field.localize:
        widget.is_localized = True
    attrs = bf.build_widget_attrs(attrs or {}, widget)
    if bf.auto_id and "id" not in widget.attrs:
        attrs.setdefault("id", bf.auto_id)
    renderer = _renderer.with_context(choice_style=choices) if choices else _renderer
    html = widget.render(name=bf.html_name, value=bf.value(), attrs=attrs, renderer=renderer)
    if bf.field.show_hidden_initial:
        html += bf.as_hidden(only_initial=True)
    return mark_safe(html)
