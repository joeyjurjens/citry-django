from dataclasses import dataclass
from functools import cached_property
from typing import Any

from citry import LibraryComponent, SlotInput
from django import forms
from django.templatetags.static import static
from django.utils.safestring import mark_safe
from django.utils.translation import gettext

from ..controls import render_widget
from ..style import Feedback, Layout, Size, Style, Variant, resolve_style

# The class of the DELETE field of a form the remove button takes care of.
_HIDDEN = {"class": "d-none"}


@dataclass(frozen=True)
class Row:
    """One form of the formset, or the blank one that "Add" clones."""

    form: forms.BaseForm
    index: int | str
    # The blank form, which the template wraps in a `<template>`.
    blank: bool
    removable: bool
    # The row's element: a `<tr>`, a card or a plain block.
    attrs: dict
    # Per-field options; DELETE is dropped for a form that has none.
    options: dict
    # The card's body, when the variant has one.
    body: dict
    # The table cells, `None` for a column this form has no field for.
    cells: tuple
    # Markup the row carries: hidden inputs, and a DELETE the remove button ticks.
    hidden: str
    hidden_fields: str
    delete: str

    @property
    def holder(self) -> dict:
        """The wrapper of the blank form: a `<template>` Django's `empty_form` goes in."""
        if not self.blank:
            return {}
        return {"tag": "template", "attrs": {"data-formset-template": True}}


class FormsetView:
    """Everything the formset's template needs, worked out from a Django formset."""

    def __init__(self, kwargs: Any):
        self.kwargs = kwargs
        self.formset = kwargs.formset
        # With the buttons there is no visible DELETE: the remove button ticks it.
        self.scripted = bool(kwargs.add)
        self.table = kwargs.variant == "table"
        self.bare = kwargs.variant == "bare"

    @cached_property
    def style(self) -> Style:
        kwargs = self.kwargs
        return resolve_style(
            None,
            layout=kwargs.layout,
            size=kwargs.size,
            label_cols=kwargs.label_cols,
            feedback=kwargs.feedback,
            show_valid=kwargs.show_valid,
            required_marker=kwargs.required_marker,
        )

    @cached_property
    def options(self) -> dict:
        options = dict(self.kwargs.fields or {})
        if self.formset.can_delete:
            # `skip` leaves it out of the form's own fields: the formset draws it, hidden.
            options.setdefault("DELETE", {"skip": True} if self.scripted else {"switch": True})
        return options

    @cached_property
    def root(self) -> dict:
        max_num = self.formset.max_num
        return {
            "data-formset": self.formset.prefix,
            **({"data-max": max_num} if self.scripted and max_num else {}),
        }

    @cached_property
    def management(self) -> str:
        fields = self.formset.management_form.hidden_fields()
        return mark_safe("".join(render_widget(bf) for bf in fields))

    @cached_property
    def errors(self) -> list[str]:
        return [*self.formset.non_form_errors()]

    @cached_property
    def script(self) -> str:
        # A file, not inline script: it works under a strict CSP.
        return static("citry_django_bootstrap/formset.js") if self.scripted else ""

    @cached_property
    def add_label(self) -> str:
        add = self.kwargs.add
        return add if isinstance(add, str) else gettext("Add")

    # --- The table

    @cached_property
    def columns(self) -> list[str]:
        """Field names, one per column.

        A new form has no DELETE when `can_delete_extra` is off, so the columns are
        the union, and a form without a field gets an empty cell.
        """
        names = [bf.name for bf in self.formset.empty_form.visible_fields()]
        if self.formset.can_delete and "DELETE" not in names:
            names.append("DELETE")
        return [name for name in names if not (self.scripted and name == "DELETE")]

    @cached_property
    def headers(self) -> list[str]:
        return [self._header(name) for name in self.columns]

    def _header(self, name: str) -> str:
        blank = self.formset.empty_form
        if name in blank.fields:
            return blank[name].label
        # Only the saved forms have a DELETE.
        return self.formset.forms[0][name].label if self.formset.forms else gettext("Delete")

    # --- The forms

    @cached_property
    def rows(self) -> list[Row]:
        saved = self.formset.initial_form_count()
        removable = self.formset.can_delete
        entries = [
            self._row(form, index, removable=removable or index >= saved)
            for index, form in enumerate(self.formset.forms)
        ]
        if self.scripted:
            blank = self._row(self.formset.empty_form, "__prefix__", removable=True, blank=True)
            entries.append(blank)
        return entries

    def _row(self, form: forms.BaseForm, index: int | str, *, removable: bool, blank=False) -> Row:
        has_delete = "DELETE" in form.fields
        cells = tuple(form[n] if n in form.fields else None for n in self.columns)
        hidden_fields = "".join(render_widget(bf) for bf in form.hidden_fields())
        delete = ""
        if self.scripted and has_delete:
            delete = render_widget(form["DELETE"], _HIDDEN)
        return Row(
            form=form,
            index=index,
            blank=blank,
            removable=self.scripted and removable,
            attrs=self._row_attrs(form, has_delete),
            body=self._body,
            options={n: o for n, o in self.options.items() if n != "DELETE" or has_delete},
            cells=tuple(bf for bf in cells if bf is None or not bf.is_hidden),
            hidden=mark_safe(hidden_fields + delete),
            hidden_fields=mark_safe(hidden_fields),
            delete=mark_safe(delete),
        )

    @cached_property
    def _body(self) -> dict:
        if self.kwargs.variant != "card":
            return {}
        return {"tag": "div", "attrs": {"class": "card-body"}}

    def _row_attrs(self, form: forms.BaseForm, has_delete: bool) -> dict:
        variant = self.kwargs.variant
        # A form the user removed before a failed submit stays removed.
        removed = self.scripted and has_delete and self.formset.is_bound and form["DELETE"].value()
        return {
            "class": {"table": "", "card": "card mb-3", "plain": "mb-3", "bare": ""}[variant],
            "data-formset-row": True,
            "hidden": True if removed else None,
        }


class Formset(LibraryComponent):
    """A Django formset: management form, errors, a block per form, and add and remove."""

    name = "bs-formset"

    class Kwargs:
        formset: Any
        # The look of every form's fields, as on <c-bs-form>.
        layout: Layout | None = None
        size: Size | None = None
        label_cols: int | str | None = None
        feedback: Feedback | None = None
        show_valid: bool | None = None
        required_marker: bool | None = None
        fields: dict | None = None
        # `card` puts each form in a card, `plain` just stacks them, `table` is one row
        # per form under a shared header, and `bare` draws nothing around a form, not even
        # the add and remove controls: you place `<c-bs-formset-add>` and
        # `<c-bs-formset-remove>` yourself.
        variant: Variant = "card"
        # The label of an "Add" button, which also gives every form a remove button.
        # Without it the formset has no JavaScript and `DELETE` is a visible switch.
        add: bool | str = False

    class Slots:
        # The layout of each form, which is also the blank one that "Add" clones. Put
        # `<c-bs-form>` in it, without `form`: it takes the form of each row. Gets `index`
        # and `template` (true for the blank form) for `<c-fill name="default" data="row">`.
        default: SlotInput | None = None
        # Replace the "Add" control, or the remove control of each form. Use
        # `<c-bs-formset-add>` and `<c-bs-formset-remove>` in them, or any element
        # that carries `data-formset-add` or `data-formset-remove`.
        add: SlotInput | None = None
        remove: SlotInput | None = None

    def template_data(self, kwargs: Kwargs, slots: Slots):
        return {"view": FormsetView(kwargs)}

    template = """
        <c-provide key="formset" c-prefix="view.formset.prefix">
        <div c-bind="view.root">
            {{ view.management }}
            <c-if cond="view.errors">
                <c-bs-alert variant="danger">
                    <c-for each="error in view.errors"><div>{{ error }}</div></c-for>
                </c-bs-alert>
            </c-if>

            <c-if cond="view.table">
                <table class="table align-middle">
                    <thead>
                        <tr>
                            <c-for each="header in view.headers">
                                <th scope="col">{{ header }}</th>
                            </c-for>
                            <th></th>
                        </tr>
                    </thead>
                    <tbody data-formset-rows>
                        <c-for each="row in view.rows">
                            <c-bs-maybe-element c-bind="row.holder">
                                <tr c-bind="row.attrs">
                                    <c-for each="cell in row.cells">
                                        <td>
                                            <c-if cond="cell">
                                                <c-bs-form-field
                                                    c-field="cell" layout="inline"
                                                    c-size="view.style.size"
                                                    c-feedback="view.style.feedback"
                                                    c-show_valid="view.style.show_valid"
                                                    c-bind="row.options.get(cell.name, {})"
                                                />
                                            </c-if>
                                        </td>
                                    </c-for>
                                    <td>
                                        {{ row.hidden }}
                                        <c-if cond="row.removable">
                                            <c-slot name="remove"><c-bs-formset-remove /></c-slot>
                                        </c-if>
                                    </td>
                                </tr>
                            </c-bs-maybe-element>
                        </c-for>
                    </tbody>
                </table>
            </c-if>
            <c-else>
                <div data-formset-rows>
                    <c-for each="row in view.rows">
                        <c-bs-maybe-element c-bind="row.holder">
                            <div c-bind="row.attrs">
                                <c-if cond="view.bare">
                                    {{ row.hidden }}
                                <c-provide
                                    key="formset_row" c-form="row.form"
                                    c-fields="row.options" c-style="view.style"
                                >
                                    <c-slot c-index="row.index" c-template="row.blank">
                                        <c-bs-form />
                                    </c-slot>
                                </c-provide>
                                </c-if>
                                <c-else>
                                    <c-bs-maybe-element c-bind="row.body">
                                        <div class="d-flex align-items-start gap-3">
                                            <div class="flex-grow-1">
                                                {{ row.hidden }}
                                                <c-provide
                                                    key="formset_row" c-form="row.form"
                                                    c-fields="row.options" c-style="view.style"
                                                >
                                                    <c-slot
                                                        c-index="row.index" c-template="row.blank"
                                                    >
                                                        <c-bs-form />
                                                    </c-slot>
                                                </c-provide>
                                            </div>
                                            <c-if cond="row.removable">
                                                <div class="flex-shrink-0 pt-1">
                                                    <c-slot name="remove">
                                                        <c-bs-formset-remove />
                                                    </c-slot>
                                                </div>
                                            </c-if>
                                        </div>
                                    </c-bs-maybe-element>
                                </c-else>
                            </div>
                        </c-bs-maybe-element>
                    </c-for>
                </div>
            </c-else>

            <c-if cond="view.scripted">
                <script c-src="view.script" defer></script>
                <c-slot name="add">
                    <c-if cond="not view.bare">
                        <c-bs-formset-add>{{ view.add_label }}</c-bs-formset-add>
                    </c-if>
                </c-slot>
            </c-if>
        </div>
        </c-provide>
    """


class FormsetAdd(LibraryComponent):
    """The "Add" control: inside a `<c-bs-formset>`, or anywhere with `formset`."""

    name = "bs-formset-add"

    class Kwargs:
        # The formset, or its prefix; only needed outside the formset.
        formset: Any = None
        variant: str = "outline-primary"

    class Slots:
        default: SlotInput | None = None

    def template_data(self, kwargs: Kwargs, slots: Slots):
        target = kwargs.formset
        if target is None:
            target = self.inject("formset").prefix
        prefix = getattr(target, "prefix", target)
        return {
            "attrs": {"type": "button", "data-formset-add": prefix},
            "variant": kwargs.variant,
            "label": gettext("Add"),
        }

    template = """
        <c-bs-button c-variant="variant" c-attrs="attrs">
            <c-slot>{{ label }}</c-slot>
        </c-bs-button>
    """


class FormsetRemove(LibraryComponent):
    """The remove control of a form: a close button, or your content as a button."""

    name = "bs-formset-remove"

    class Kwargs:
        # Names the close button for screen readers.
        label: str = ""
        variant: str = "outline-danger"

    class Slots:
        default: SlotInput | None = None

    def template_data(self, kwargs: Kwargs, slots: Slots):
        label = kwargs.label or gettext("Remove")
        return {
            "attrs": {"type": "button", "data-formset-remove": True, "aria-label": label},
            "variant": kwargs.variant,
            "filled": slots.default is not None,
        }

    template = """
        <c-if cond="filled">
            <c-bs-button c-variant="variant" c-attrs="attrs"><c-slot /></c-bs-button>
        </c-if>
        <c-else><c-bs-close-button c-attrs="attrs" /></c-else>
    """
