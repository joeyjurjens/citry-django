"""A page showing every Django form field and widget, drawn by the Bootstrap renderer."""

import datetime
import decimal
import uuid

from django import forms
from django.forms import formset_factory
from django.shortcuts import render

from citry_django_bootstrap import BootstrapFormRenderer

CHOICES = [("a", "Alpha"), ("b", "Beta"), ("c", "Gamma")]
GROUPED = [("Letters", [("a", "Alpha"), ("b", "Beta")]), ("Numbers", [("1", "One"), ("2", "Two")])]


class StoredFile:
    """Stands in for a saved file, so the clearable input shows its initial state."""

    name = "uploads/report.pdf"
    url = "/media/uploads/report.pdf"

    def __str__(self):
        return self.name


class GalleryForm(forms.Form):
    default_renderer = BootstrapFormRenderer()

    # Text
    char = forms.CharField(help_text="CharField / TextInput")
    placeholder = forms.CharField(
        widget=forms.TextInput(attrs={"placeholder": "With a placeholder"}), required=False
    )
    textarea = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), required=False)
    email = forms.EmailField()
    url = forms.URLField()
    password = forms.CharField(widget=forms.PasswordInput(render_value=True))
    search = forms.CharField(widget=forms.SearchInput, required=False)
    tel = forms.CharField(widget=forms.TelInput, required=False)
    slug = forms.SlugField()
    regex = forms.RegexField(regex=r"^\d{4}$", help_text="Four digits")
    uuid = forms.UUIDField()
    ip = forms.GenericIPAddressField()
    json = forms.JSONField(required=False)

    # Numbers
    integer = forms.IntegerField()
    float = forms.FloatField()
    decimal = forms.DecimalField()
    range = forms.IntegerField(
        widget=forms.NumberInput(attrs={"type": "range", "min": 0, "max": 10})
    )
    color = forms.CharField(widget=forms.ColorInput, required=False)

    # Dates and times
    date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    select_date = forms.DateField(widget=forms.SelectDateWidget)
    time = forms.TimeField(widget=forms.TimeInput(attrs={"type": "time"}))
    datetime = forms.DateTimeField(widget=forms.DateTimeInput(attrs={"type": "datetime-local"}))
    split_datetime = forms.SplitDateTimeField()
    duration = forms.DurationField()

    # Choices
    boolean = forms.BooleanField(help_text="BooleanField / CheckboxInput")
    null_boolean = forms.NullBooleanField(widget=forms.NullBooleanSelect, required=False)
    select = forms.ChoiceField(choices=[("", "---------"), *CHOICES])
    grouped = forms.ChoiceField(choices=[("", "---------"), *GROUPED])
    select_multiple = forms.MultipleChoiceField(choices=CHOICES)
    radio = forms.ChoiceField(choices=CHOICES, widget=forms.RadioSelect)
    checkboxes = forms.MultipleChoiceField(choices=CHOICES, widget=forms.CheckboxSelectMultiple)
    grouped_radio = forms.ChoiceField(choices=GROUPED, widget=forms.RadioSelect)

    # Files
    file = forms.FileField()
    stored_file = forms.FileField(required=False)
    optional_stored_file = forms.FileField(required=False)
    image = forms.ImageField(required=False)

    # States
    disabled = forms.CharField(disabled=True, initial="Disabled", required=False)
    readonly = forms.CharField(
        widget=forms.TextInput(attrs={"readonly": True}), initial="Read only", required=False
    )
    hidden = forms.CharField(widget=forms.HiddenInput, initial="hidden value", required=False)
    multiple_hidden = forms.MultipleChoiceField(
        choices=CHOICES, widget=forms.MultipleHiddenInput, initial=["a", "b"], required=False
    )


INITIAL = {
    "char": "Hello",
    "email": "joey@example.com",
    "url": "https://example.com",
    "password": "secret",
    "slug": "a-slug",
    "regex": "1234",
    "uuid": uuid.UUID(int=1),
    "ip": "127.0.0.1",
    "integer": 7,
    "float": 1.5,
    "decimal": decimal.Decimal("9.99"),
    "range": 5,
    "date": datetime.date(2026, 1, 31),
    "select_date": datetime.date(2026, 1, 31),
    "time": datetime.time(12, 30),
    "datetime": datetime.datetime(2026, 1, 31, 12, 30),
    "split_datetime": datetime.datetime(2026, 1, 31, 12, 30),
    "duration": datetime.timedelta(hours=1),
    "boolean": True,
    "select": "b",
    "select_multiple": ["a", "c"],
    "radio": "b",
    "checkboxes": ["a", "c"],
    "grouped_radio": "2",
    "stored_file": StoredFile(),
    "optional_stored_file": StoredFile(),
}


class ContactForm(forms.Form):
    first_name = forms.CharField()
    last_name = forms.CharField()
    email = forms.EmailField(help_text="We never share it")
    topic = forms.ChoiceField(choices=[("", "Choose..."), *CHOICES])
    message = forms.CharField(widget=forms.Textarea(attrs={"rows": 4}))
    subscribe = forms.BooleanField(required=False)


class OptionsForm(forms.Form):
    username = forms.CharField()
    price = forms.DecimalField()
    website = forms.URLField()
    newsletter = forms.BooleanField(required=False)
    notify = forms.BooleanField(required=False)
    size = forms.ChoiceField(choices=CHOICES, widget=forms.RadioSelect)
    extras = forms.MultipleChoiceField(choices=CHOICES, widget=forms.CheckboxSelectMultiple)
    alignment = forms.ChoiceField(choices=CHOICES, widget=forms.RadioSelect)
    features = forms.MultipleChoiceField(choices=CHOICES, widget=forms.CheckboxSelectMultiple)
    city = forms.CharField()
    zip = forms.CharField()
    country = forms.ChoiceField(choices=CHOICES)


class QuickForm(forms.Form):
    username = forms.CharField()
    email = forms.EmailField()
    remember = forms.BooleanField(required=False)


class ItemForm(forms.Form):
    name = forms.CharField()
    quantity = forms.IntegerField(min_value=1)
    note = forms.CharField(required=False)


ItemFormSet = formset_factory(
    ItemForm, extra=1, can_delete=True, can_order=False, min_num=1, max_num=4, validate_min=True
)


OrderedItemFormSet = formset_factory(
    ItemForm, extra=1, can_delete=True, can_delete_extra=False, can_order=True, max_num=5
)


def form_gallery(request):
    layout = request.GET.get("layout", "stacked")
    size = request.GET.get("size") or None
    return render(
        request,
        "testproject/form_gallery.html",
        {
            "form": GalleryForm(initial=INITIAL),
            # Bound with nothing valid, so every field shows its error state.
            "invalid": GalleryForm({"email": "nope", "integer": "x", "char": ""}),
            "contact": ContactForm({"email": "nope"}),
            "options": OptionsForm(
                {"username": "joey", "price": "x", "size": "a", "features": ["a"], "city": "Breda"}
            ),
            "options_ok": OptionsForm(
                {
                    "username": "joey",
                    "price": "9",
                    "website": "https://x.nl",
                    "size": "a",
                    "extras": ["a"],
                    "alignment": "b",
                    "features": ["a", "c"],
                    "city": "Breda",
                    "zip": "4811",
                    "country": "a",
                }
            ),
            "items": ItemFormSet(
                {
                    "form-TOTAL_FORMS": "2",
                    "form-INITIAL_FORMS": "0",
                    "form-MIN_NUM_FORMS": "1",
                    "form-MAX_NUM_FORMS": "4",
                    "form-0-name": "Chair",
                    "form-0-quantity": "0",
                    "form-1-name": "Table",
                    "form-1-quantity": "2",
                }
            ),
            "items_plain": ItemFormSet(prefix="plain"),
            "items_custom": ItemFormSet(
                prefix="custom", initial=[{"name": "Lamp", "quantity": 2, "note": "Warm white"}]
            ),
            "items_ordered": OrderedItemFormSet(
                prefix="ordered",
                initial=[{"name": "Desk", "quantity": 1}, {"name": "Chair", "quantity": 4}],
            ),
            "items_renderer": formset_factory(
                ItemForm, extra=2, can_delete=True, renderer=BootstrapFormRenderer()
            )(prefix="renderer"),
            "items_table": ItemFormSet(prefix="table"),
            "quick": QuickForm({"username": "joey", "email": "nope"}),
            "quick_unbound": QuickForm(),
            "layout": layout,
            "size": size,
            "layouts": ["stacked", "floating", "horizontal"],
        },
    )
