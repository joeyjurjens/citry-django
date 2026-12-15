"""The small pieces a field is assembled from."""

from typing import Any

from citry import LibraryComponent, SlotInput


class MaybeElement(LibraryComponent):
    """
    Its content inside an element, or on its own when there is no `tag`.

    Internal. It lets a template put an element around some content only
    when a layout needs one (a column, an input group, the `<template>` of a
    formset's blank form) without writing the content out once per case.
    """

    name = "bs-maybe-element"
    simple = True

    class Kwargs:
        tag: str | None = None
        attrs: dict | None = None

    class Slots:
        default: SlotInput | None = None

    @staticmethod
    def template_data(kwargs: Kwargs, slots: Slots):
        return {"tag": kwargs.tag, "attrs": kwargs.attrs or {}}

    # `<c-element>` cannot make a `<template>`, so that tag is written out.
    template = """
        <c-if cond="tag == 'template'">
            <template c-bind="attrs"><c-slot /></template>
        </c-if>
        <c-elif cond="tag">
            <c-element c-is="tag" c-bind="attrs"><c-slot /></c-element>
        </c-elif>
        <c-else>
            <c-slot />
        </c-else>
    """


class FormFieldGroup(LibraryComponent):
    """A control with an input group's addons around it, or a floating label, or both."""

    name = "bs-form-field-group"

    class Kwargs:
        view: Any

    class Slots:
        prepend: SlotInput | None = None
        append: SlotInput | None = None

    def template_data(self, kwargs: Kwargs, slots: Slots):
        return {"view": kwargs.view}

    template = """
        <c-if cond="view.addons">
            <c-bs-input-group c-size="view.style.size">
                <c-if cond="view.kwargs.prepend">
                    <c-bs-input-group-text>{{ view.kwargs.prepend }}</c-bs-input-group-text>
                </c-if>
                <c-slot name="prepend" />
                <c-if cond="view.floating">
                    <c-bs-form-floating>
                        {{ view.widget_html }}
                        {{ view.label_floating }}
                    </c-bs-form-floating>
                </c-if>
                <c-else>
                    {{ view.widget_html }}
                </c-else>
                <c-if cond="view.kwargs.append">
                    <c-bs-input-group-text>{{ view.kwargs.append }}</c-bs-input-group-text>
                </c-if>
                <c-slot name="append" />
            </c-bs-input-group>
        </c-if>
        <c-else>
            <c-bs-form-floating>
                {{ view.widget_html }}
                {{ view.label_floating }}
            </c-bs-form-floating>
        </c-else>
    """


class FormFieldNotes(LibraryComponent):
    """The help text of a field, and its errors."""

    name = "bs-form-field-notes"

    class Kwargs:
        # Already safe HTML when it is a field's own help text.
        help_text: str | None = None
        help_id: str | None = None
        errors: tuple = ()
        error_id: str | None = None
        tooltip: bool = False

    def template_data(self, kwargs: Kwargs, slots):
        kind = "tooltip" if kwargs.tooltip else "feedback"
        return {
            "help_text": kwargs.help_text,
            "help_id": kwargs.help_id,
            "errors": kwargs.errors,
            "error_id": kwargs.error_id,
            "error_class": f"invalid-{kind} d-block",
        }

    template = """
        <c-if cond="help_text">
            <c-bs-form-text c-attrs="{'id': help_id}">{{ help_text }}</c-bs-form-text>
        </c-if>
        <c-if cond="errors">
            <div c-class="error_class" c-id="error_id">
                <c-for each="error in errors"><div>{{ error }}</div></c-for>
            </div>
        </c-if>
    """
