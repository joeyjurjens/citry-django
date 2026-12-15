"""The vocabulary shared by the form, field and formset components."""

from dataclasses import dataclass, replace
from typing import Literal

Layout = Literal["stacked", "floating", "horizontal", "inline"]
Size = Literal["sm", "lg"]
Feedback = Literal["inline", "tooltip"]
Variant = Literal["card", "plain", "table", "bare"]


@dataclass(frozen=True)
class Style:
    """How the fields of a form look. A form hands it down to every field it contains."""

    layout: Layout = "stacked"
    size: Size | None = None
    # Width of the label column out of 12, for the horizontal layout.
    label_cols: int = 3
    feedback: Feedback = "inline"
    show_valid: bool = False
    # Mark required fields in the label text, for sighted and screen reader users alike.
    required_marker: bool = False


def resolve_style(inherited: Style | None, **given: object) -> Style:
    """`inherited` (a form's style), with every option that was actually given on top."""
    given = {key: value for key, value in given.items() if value is not None}
    if "label_cols" in given:
        given["label_cols"] = int(given["label_cols"])
    return replace(inherited or Style(), **given)


@dataclass(frozen=True)
class ChoiceStyle:
    """How a group of radios or checkboxes looks; the widget templates read it."""

    switch: bool = False
    inline: bool = False
    reverse: bool = False
    # A toggle-button group; a string is the Bootstrap variant.
    buttons: bool | str = False
    size: Size | None = None
    invalid: bool = False
    valid: bool = False
    # The id of the legend that labels a toggle-button group.
    legend_id: str = ""

    def check_type(self, input_type: str) -> str:
        """The `type` of `<c-bs-form-check>` for a radio or checkbox."""
        return "switch" if self.switch and input_type == "checkbox" else input_type

    @property
    def button_variant(self) -> str:
        return self.buttons if isinstance(self.buttons, str) else "primary"
