"""What a design system needs to know about a Django form, with no markup in it."""

from dataclasses import dataclass

from django import forms
from django.forms import widgets

#: Input types Bootstrap cannot put a floating label on.
NOT_FLOATABLE = {"checkbox", "radio", "file", "range", "color", "hidden"}


def kind(widget: forms.Widget) -> str:
    """`hidden`, `check` (one checkbox), `group` (fieldset) or `control`."""
    if widget.is_hidden:
        return "hidden"
    if isinstance(widget, forms.CheckboxInput):
        return "check"
    if widget.use_fieldset:
        return "group"
    return "control"


def is_choice_group(widget: forms.Widget) -> bool:
    return isinstance(widget, widgets.ChoiceWidget) and widget.input_type in ("radio", "checkbox")


def is_textlike(widget: forms.Widget) -> bool:
    if isinstance(widget, widgets.Textarea):
        return True
    return isinstance(widget, widgets.Input) and widget.input_type not in NOT_FLOATABLE


def floatable(widget: forms.Widget) -> bool:
    if isinstance(widget, forms.Select):
        return not widget.allow_multiple_selected
    return is_textlike(widget)


def target_id(bf: forms.BoundField) -> str:
    """
    The id of the element an error link or a focus should go to.

    A group of radios or a multi-widget has no element with the field's own id,
    so it is the first option or part.
    """
    if bf.id_for_label:
        return bf.id_for_label
    widget = bf.field.widget
    if bf.auto_id and (is_choice_group(widget) or isinstance(widget, widgets.MultiWidget)):
        return f"{bf.auto_id}_0"
    return bf.auto_id or ""


@dataclass(frozen=True)
class Problem:
    """One error of a form, with the control it belongs to (none for a non-field error)."""

    message: str
    target: str = ""
    label: str = ""


def error_summary(form: forms.BaseForm) -> list[Problem]:
    """Every error on a form, in reading order."""
    problems = [Problem(message) for message in form.non_field_errors()]
    for bf in form:
        problems.extend(Problem(message, target_id(bf), bf.label) for message in bf.errors)
    return problems


def describedby(bf: forms.BoundField, help_text: str | None) -> str:
    """The ids of a field's help text and errors, in the order they are read."""
    if not bf.auto_id:
        return ""
    ids = [
        f"{bf.auto_id}_helptext" if help_text else "",
        f"{bf.auto_id}_error" if bf.errors else "",
    ]
    return " ".join(i for i in ids if i)
