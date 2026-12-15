from typing import Any

import citry_bootstrap
from citry import LibraryComponent, SlotInput
from django import forms
from django.utils.safestring import mark_safe
from django.utils.translation import gettext

from ..controls import render_widget
from ..state import error_summary
from ..style import Feedback, Layout, Size, resolve_style


def unknown_field(name: str, where: str, form: forms.BaseForm) -> ValueError:
    fields = ", ".join(form.fields)
    return ValueError(f"{name!r} in `{where}` is not a field of {type(form).__name__}: {fields}")


def hidden_inputs(form: forms.BaseForm) -> str:
    return "".join(render_widget(bf) for bf in form.hidden_fields())


def problems_of(form: forms.BaseForm) -> list[str]:
    """Errors with no field to show them: the form's own, and those of hidden fields."""
    problems = [*form.non_field_errors()]
    for bf in form.hidden_fields():
        problems.extend(f"({bf.name}) {error}" for error in bf.errors)
    return problems


class Form(citry_bootstrap.Form):
    """
    A whole Django form as Bootstrap; fill the slot to place the fields yourself.

    This takes the place of citry-bootstrap's `<c-bs-form>`: without `form` it is
    that, a `<form>` element around the slot.
    """

    name = "bs-form"

    class Kwargs:
        # What `<c-bs-form>` takes without a Django form.
        validated: bool = False
        attrs: dict | None = None
        form: Any = None
        # The look of the fields; inside a formset, the formset's unless given here.
        layout: Layout | None = None
        size: Size | None = None
        label_cols: int | str | None = None
        feedback: Feedback | None = None
        show_valid: bool | None = None
        required_marker: bool | None = None
        # List every error at the top, each linking to its field, and focus it on load.
        # A string is the heading.
        error_summary: bool | str = False
        # Per-field options, by field name: `{"price": {"prepend": "EUR"}}`.
        fields: dict | None = None

    class Slots:
        default: SlotInput | None = None

    def template_data(self, kwargs: Kwargs, slots: Slots):
        form, options = kwargs.form, kwargs.fields or {}
        row = None
        if form is None:
            # Inside a formset's form, this is that form.
            row = self.inject("formset_row", None)
            if row is None:
                return {**super().template_data(kwargs, slots), "form": None}
            form, options = row.form, {**row.fields, **options}
        for name in options:
            if name not in form.fields:
                raise unknown_field(name, "fields", form)

        style = resolve_style(
            row.style if row else None,
            layout=kwargs.layout,
            size=kwargs.size,
            label_cols=kwargs.label_cols,
            feedback=kwargs.feedback,
            show_valid=kwargs.show_valid,
            required_marker=kwargs.required_marker,
        )
        problems = problems_of(form)
        summary = kwargs.error_summary and (form.errors or problems)
        return {
            "form": form,
            "style": style,
            "cells": [
                (bf.name, options.get(bf.name, {}))
                for bf in form.visible_fields()
                if not options.get(bf.name, {}).get("skip")
            ],
            "inline": style.layout == "inline",
            "summary": {"form": form, "title": kwargs.error_summary} if summary else None,
            "problems": [] if summary else problems,
            # A formset's row has its hidden inputs drawn by the formset.
            "hidden": ""
            if row
            else mark_safe("".join(render_widget(bf) for bf in form.hidden_fields())),
        }

    template = """
        <c-if cond="form is None">
            <form c-bind="form_attrs"><c-slot /></form>
        </c-if>
        <c-else>
        <c-provide key="django_form" c-form="form" c-style="style">
            <c-if cond="summary">
                <c-bs-form-error-summary c-bind="summary" />
            </c-if>
            <c-elif cond="problems">
                <c-bs-alert variant="danger">
                    <c-for each="problem in problems"><div>{{ problem }}</div></c-for>
                </c-bs-alert>
            </c-elif>
            <c-slot>
                <c-if cond="inline">
                    <div class="row row-cols-lg-auto g-3 align-items-center">
                        <c-for each="name, options in cells">
                            <c-bs-form-field c-name="name" c-bind="options" />
                        </c-for>
                    </div>
                </c-if>
                <c-else>
                    <c-for each="name, options in cells">
                        <c-bs-form-field c-name="name" c-bind="options" />
                    </c-for>
                </c-else>
            </c-slot>
            {{ hidden }}
        </c-provide>
        </c-else>
    """


class FormErrorSummary(LibraryComponent):
    """One list of every error of a form, each linking to its control; it takes focus."""

    name = "bs-form-error-summary"

    class Kwargs:
        form: Any
        # The heading; `True` for the default.
        title: bool | str = True

    def template_data(self, kwargs: Kwargs, slots):
        title = kwargs.title if isinstance(kwargs.title, str) else gettext("There is a problem")
        return {"problems": error_summary(kwargs.form), "title": title}

    template = """
        <c-bs-alert
            variant="danger"
            c-attrs="{'tabindex': '-1', 'autofocus': True, 'data-error-summary': True}"
        >
            <h2 class="alert-heading h6">{{ title }}</h2>
            <ul class="mb-0">
                <c-for each="problem in problems">
                    <li>
                        <c-if cond="problem.target">
                            <a c-href="'#' + problem.target">
                                {{ problem.label }}: {{ problem.message }}
                            </a>
                        </c-if>
                        <c-else>{{ problem.message }}</c-else>
                    </li>
                </c-for>
            </ul>
        </c-bs-alert>
    """
