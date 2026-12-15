from functools import cached_property
from typing import Any

from citry import LibraryComponent, SlotInput, merge_attrs
from django import forms
from django.forms.utils import flatatt
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.utils.translation import gettext

from ..controls import render_widget
from ..state import describedby, floatable, is_textlike
from ..state import kind as widget_kind
from ..style import ChoiceStyle, Feedback, Layout, Size, Style, resolve_style


class FieldView:
    """
    Everything the field's template needs, worked out from a bound field.

    The template draws the field with components. The label is the one element
    built here, because it sits in a different place for each kind of field.
    """

    def __init__(self, bf: forms.BoundField, style: Style, kwargs: Any, *, slotted: bool):
        self.bf = bf
        self.style = style
        self.kwargs = kwargs
        # The `prepend` or `append` slot is filled, so the control gets an input group.
        self.slotted = slotted

    # --- What kind of field this is

    @cached_property
    def widget(self) -> forms.Widget:
        return self.bf.field.widget

    @cached_property
    def kind(self) -> str:
        """`check` (one checkbox), `group` (a fieldset) or `control`."""
        return widget_kind(self.widget)

    @cached_property
    def invalid(self) -> bool:
        return bool(self.bf.errors)

    @cached_property
    def valid(self) -> bool:
        return self.style.show_valid and self.bf.form.is_bound and not self.invalid

    @cached_property
    def horizontal(self) -> bool:
        return self.style.layout == "horizontal"

    @cached_property
    def floating(self) -> bool:
        return self.style.layout == "floating" and self.kind == "control" and floatable(self.widget)

    @cached_property
    def tooltip(self) -> bool:
        return self.style.feedback == "tooltip"

    @cached_property
    def addons(self) -> bool:
        wanted = self.kwargs.prepend or self.kwargs.append or self.slotted
        return self.kind == "control" and bool(wanted)

    # --- Help text and errors

    @cached_property
    def help_text(self) -> str | None:
        given = self.kwargs.help
        if given is None:
            # A field's own help text is HTML by Django's convention; `help=` is not.
            return mark_safe(self.bf.help_text) if self.bf.help_text else None
        return given or None

    @cached_property
    def legend_id(self) -> str:
        return f"{self.bf.auto_id}_legend" if self.bf.auto_id else ""

    @cached_property
    def has_notes(self) -> bool:
        return bool(self.help_text or self.invalid)

    @cached_property
    def notes(self) -> dict:
        auto_id = self.bf.auto_id
        return {
            "help_text": self.help_text,
            "help_id": f"{auto_id}_helptext" if auto_id else None,
            "errors": tuple(self.bf.errors),
            "error_id": f"{auto_id}_error" if auto_id else None,
            "tooltip": self.tooltip,
        }

    # --- The outer element

    @cached_property
    def tag(self) -> str:
        return "fieldset" if self.kind == "group" else "div"

    @cached_property
    def attrs(self) -> dict:
        layout = self.style.layout
        # A tooltip hangs below the field, so an invalid field needs the room.
        spacing = "mb-5" if self.tooltip and self.invalid else "mb-3"
        base = {"horizontal": f"row {spacing}", "inline": "col-12"}.get(layout, spacing)
        classes = [base, self.bf.css_classes(), "position-relative" if self.tooltip else ""]
        described = {}
        if self.kind == "group":
            described = {"aria-describedby": describedby(self.bf, self.help_text) or None}
        return merge_attrs(self.kwargs.attrs or {}, {"class": classes}, described)

    # --- The control

    @cached_property
    def control_attrs(self) -> dict:
        """What the widget gets on top of its own attributes."""
        widget, kwargs = self.widget, self.kwargs
        size = self.style.size
        base = "form-select" if isinstance(widget, forms.Select) else "form-control"
        styled = size and not isinstance(widget, (forms.CheckboxInput, forms.RadioSelect))
        state = "is-invalid" if self.invalid else "is-valid" if self.valid else ""
        # Extra attributes replace the widget's own, so its classes are carried over.
        attrs = merge_attrs(
            kwargs.widget_attrs or {},
            {"class": [widget.attrs.get("class", ""), f"{base}-{size}" if styled else "", state]},
        )
        if kwargs.switch and self.kind == "check":
            attrs["role"] = "switch"
        if self.kind != "group" and (ids := describedby(self.bf, self.help_text)):
            attrs.setdefault("aria-describedby", ids)
        if self.placeholder and "placeholder" not in widget.attrs:
            attrs.setdefault("placeholder", self.placeholder)
        return attrs

    @cached_property
    def placeholder(self) -> str | None:
        """Floating labels and inline forms put the label inside the control."""
        inline_text = self.style.layout == "inline" and is_textlike(self.widget)
        return self.label_text if (self.floating or inline_text) else None

    @cached_property
    def widget_html(self) -> str:
        kwargs = self.kwargs
        choices = ChoiceStyle(
            switch=kwargs.switch,
            inline=kwargs.inline,
            reverse=kwargs.reverse,
            buttons=kwargs.buttons,
            size=self.style.size,
            invalid=self.invalid,
            valid=self.valid,
            legend_id=self.legend_id if self.label_text else "",
        )
        return render_widget(self.bf, self.control_attrs, choices)

    # --- The label

    @cached_property
    def label_text(self) -> str:
        given = self.kwargs.label
        return self.bf.label if given is None else given

    @cached_property
    def label(self) -> str:
        """The `<label>`, or the `<legend>` of a group; empty when the field has no label."""
        if not self.label_text:
            return ""
        group = self.kind == "group"
        tag = "legend" if group else "label"
        attrs = merge_attrs(
            {"class": self._label_classes()},
            {"id": self.legend_id or None} if group else {"for": self.bf.id_for_label or None},
        )
        return format_html(
            "<{tag}{attrs}>{text}</{tag}>",
            tag=tag,
            attrs=flatatt(attrs),
            text=self._label_text_with_extras(),
        )

    def _label_classes(self) -> list[str]:
        kind, style = self.kind, self.style
        if kind == "check":
            return ["form-check-label"]
        classes = []
        if not self.floating:
            if kind == "group":
                classes.append("col-form-label pt-0" if self.horizontal else "form-label fs-6")
            else:
                classes.append("col-form-label" if self.horizontal else "form-label")
        if self.horizontal:
            classes.append(f"col-form-label-{style.size}" if style.size else "")
            classes.append(f"col-sm-{style.label_cols}")
        if self.kwargs.hide_label or (style.layout == "inline" and kind != "group"):
            classes.append("visually-hidden")
        return classes

    def _label_text_with_extras(self) -> str:
        """The label text, with the suffix and the required marker."""
        text = self.label_text
        suffix = self.bf.field.label_suffix
        # Django's default ":" is not wanted in Bootstrap; any other suffix is.
        if suffix is None and self.bf.form.label_suffix != gettext(":"):
            suffix = self.bf.form.label_suffix
        if suffix and str(text)[-1:] not in ":?.!":
            text = format_html("{}{}", text, suffix)
        if self.style.required_marker and self.bf.field.required:
            text = format_html(
                '{}<span class="text-danger" aria-hidden="true"> *</span>'
                '<span class="visually-hidden"> ({})</span>',
                text,
                gettext("required"),
            )
        return text

    # The label is drawn in one of three places, depending on the field.

    @cached_property
    def label_above(self) -> str:
        return self.label if self.kind != "check" and not self.floating else ""

    @cached_property
    def label_floating(self) -> str:
        return self.label if self.floating else ""

    @cached_property
    def label_after(self) -> str:
        return self.label if self.kind == "check" else ""

    # --- What goes around the control

    @cached_property
    def grouped(self) -> bool:
        """Whether the control sits in an input group or a floating label."""
        return self.addons or self.floating

    @cached_property
    def column(self) -> dict:
        """Kwargs of the `<c-bs-col>` beside the label in the horizontal layout."""
        cols = self.style.label_cols
        # A single checkbox has no label column, so it is moved over instead.
        offset = {"class": f"offset-sm-{cols}"} if self.kind == "check" else {}
        return {"sm": 12 - cols, "attrs": offset}

    @cached_property
    def check_type(self) -> str:
        return "switch" if self.kwargs.switch else "checkbox"


class FormField(LibraryComponent):
    """One Django form field: label, widget, help text and errors, as Bootstrap."""

    name = "bs-form-field"

    class Kwargs:
        # Which field: a bound field, or its name on a form
        form: Any = None
        name: str | None = None
        field: Any = None
        # Layout; each is inherited from an enclosing <c-bs-form>
        layout: Layout | None = None
        size: Size | None = None
        label_cols: int | str | None = None
        feedback: Feedback | None = None
        show_valid: bool | None = None
        required_marker: bool | None = None
        # Text
        label: str | None = None
        help: str | None = None
        hide_label: bool = False
        # Radios and checkboxes
        switch: bool = False
        inline: bool = False
        reverse: bool = False
        buttons: bool | str = False
        # Input group addons; the `prepend` and `append` slots take richer content
        prepend: str | None = None
        append: str | None = None
        # Escape hatches: attributes for the widget, and for the field's outer element
        widget_attrs: dict | None = None
        attrs: dict | None = None

    class Slots:
        prepend: SlotInput | None = None
        append: SlotInput | None = None

    def template_data(self, kwargs: Kwargs, slots: Slots):
        parent = self.inject("django_form", None)

        bf = self._bound_field(kwargs, parent or self.inject("formset_row", None))
        if widget_kind(bf.field.widget) == "hidden":
            return {"hidden": render_widget(bf, kwargs.widget_attrs), "view": None}

        style = resolve_style(
            parent.style if parent else None,
            layout=kwargs.layout,
            size=kwargs.size,
            label_cols=kwargs.label_cols,
            feedback=kwargs.feedback,
            show_valid=kwargs.show_valid,
            required_marker=kwargs.required_marker,
        )
        slotted = bool(slots.prepend or slots.append)
        return {"hidden": None, "view": FieldView(bf, style, kwargs, slotted=slotted)}

    @staticmethod
    def _bound_field(kwargs: Kwargs, parent: Any) -> forms.BoundField:
        if kwargs.field is not None:
            return kwargs.field
        form = kwargs.form if kwargs.form is not None else getattr(parent, "form", None)
        if form is None or not kwargs.name:
            msg = (
                "<c-bs-form-field> needs `field` (a bound field), or `name` plus a form: "
                "pass `form`, or put it inside <c-bs-form> or a <c-bs-formset>."
            )
            raise ValueError(msg)
        return form[kwargs.name]

    template = """
        <c-if cond="hidden is not None">
            {{ hidden }}
        </c-if>
        <c-else>
            <c-bs-form-group c-as_="view.tag" c-attrs="view.attrs">
                <c-if cond="view.kind == 'check'">
                    <c-if cond="view.horizontal">
                        <c-bs-col c-bind="view.column">
                            <c-bs-form-check
                                c-type="view.check_type" c-reverse="view.kwargs.reverse"
                            >
                                {{ view.widget_html }}
                                {{ view.label_after }}
                            </c-bs-form-check>
                            <c-if cond="view.has_notes">
                                <c-bs-form-field-notes c-bind="view.notes" />
                            </c-if>
                        </c-bs-col>
                    </c-if>
                    <c-else>
                        <c-bs-form-check c-type="view.check_type" c-reverse="view.kwargs.reverse">
                            {{ view.widget_html }}
                            {{ view.label_after }}
                        </c-bs-form-check>
                        <c-if cond="view.has_notes">
                            <c-bs-form-field-notes c-bind="view.notes" />
                        </c-if>
                    </c-else>
                </c-if>
                <c-else>
                    {{ view.label_above }}
                    <c-if cond="view.horizontal">
                        <c-bs-col c-bind="view.column">
                            <c-if cond="view.grouped">
                                <c-bs-form-field-group c-view="view">
                                    <c-fill name="prepend"><c-slot name="prepend" /></c-fill>
                                    <c-fill name="append"><c-slot name="append" /></c-fill>
                                </c-bs-form-field-group>
                            </c-if>
                            <c-else>
                                {{ view.widget_html }}
                            </c-else>
                            <c-if cond="view.has_notes">
                                <c-bs-form-field-notes c-bind="view.notes" />
                            </c-if>
                        </c-bs-col>
                    </c-if>
                    <c-else>
                        <c-if cond="view.grouped">
                            <c-bs-form-field-group c-view="view">
                                <c-fill name="prepend"><c-slot name="prepend" /></c-fill>
                                <c-fill name="append"><c-slot name="append" /></c-fill>
                            </c-bs-form-field-group>
                        </c-if>
                        <c-else>
                            {{ view.widget_html }}
                        </c-else>
                        <c-if cond="view.has_notes">
                            <c-bs-form-field-notes c-bind="view.notes" />
                        </c-if>
                    </c-else>
                </c-else>
            </c-bs-form-group>
        </c-else>
    """
