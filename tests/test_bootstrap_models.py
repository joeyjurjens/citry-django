"""Model forms and model formsets, submitted the way a browser would."""

import re
from html.parser import HTMLParser

import pytest
from django.db import connection, models
from django.forms import inlineformset_factory, modelform_factory, modelformset_factory
from django.http import QueryDict
from django.template import engines

from citry_django_bootstrap import BootstrapFormRenderer


class Author(models.Model):
    name = models.CharField(max_length=50)

    class Meta:
        app_label = "testproject"


class Tag(models.Model):
    name = models.CharField(max_length=50)

    class Meta:
        app_label = "testproject"


class Book(models.Model):
    title = models.CharField(max_length=50)
    author = models.ForeignKey(Author, on_delete=models.CASCADE, null=True, blank=True)
    tags = models.ManyToManyField(Tag, blank=True)

    class Meta:
        app_label = "testproject"


class Chapter(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    title = models.CharField(max_length=50)

    class Meta:
        app_label = "testproject"


@pytest.fixture
def db_models(transactional_db):
    created = (Author, Tag, Book, Chapter)
    with connection.schema_editor() as editor:
        for model in created:
            editor.create_model(model)
    yield
    with connection.schema_editor() as editor:
        for model in reversed(created):
            editor.delete_model(model)


class Browser(HTMLParser):
    """The name/value pairs a browser would submit, `<template>` content excluded."""

    def __init__(self):
        super().__init__()
        self.data, self.select, self.area, self.template = [], None, None, 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        name = a.get("name")
        if tag == "template":
            self.template += 1
        if self.template:
            return
        if tag == "option" and self.select and "selected" in a:
            self.data.append((self.select, a.get("value", "")))
        if not name:
            return
        if tag == "input" and a.get("type") not in ("submit", "button", "file"):
            if a.get("type") not in ("checkbox", "radio") or "checked" in a:
                self.data.append((name, a.get("value", "on" if "checked" in a else "")))
        elif tag == "select":
            self.select = name
        elif tag == "textarea":
            self.area = [name, ""]

    def handle_endtag(self, tag):
        if tag == "template":
            self.template -= 1
        elif tag == "select":
            self.select = None
        elif tag == "textarea" and self.area:
            self.data.append(tuple(self.area))
            self.area = None

    def handle_data(self, data):
        if self.area:
            self.area[1] += data


def submit(html, **changes):
    """What the page would post, with `changes` standing in for the user's edits."""
    parser = Browser()
    parser.feed(html)
    query = QueryDict(mutable=True)
    for key, value in parser.data:
        if key not in changes:
            query.appendlist(key, value)
    for key, value in changes.items():
        query.setlist(key, value if isinstance(value, list) else [value])
    return query


def add_row(html, query, prefix="form"):
    """What the shipped script does for "Add": clone the template, bump TOTAL_FORMS."""
    index = int(query[f"{prefix}-TOTAL_FORMS"])
    template = re.search(r"<template[^>]*>(.*?)</template>", html, re.S).group(1)
    parser = Browser()
    parser.feed(template.replace("__prefix__", str(index)))
    for key, value in parser.data:
        query.appendlist(key, value)
    query[f"{prefix}-TOTAL_FORMS"] = str(index + 1)
    return index


def draw(template, **context):
    return engines["citry"].from_string(template).render(context)


@pytest.fixture
def library(db_models):
    ann = Author.objects.create(name="Ann")
    bob = Author.objects.create(name="Bob")
    x, y = Tag.objects.create(name="x"), Tag.objects.create(name="y")
    dune = Book.objects.create(title="Dune", author=bob)
    dune.tags.set([y])
    emma = Book.objects.create(title="Emma", author=ann)
    return dune, emma, x, y


@pytest.mark.parametrize("how", ["component", "renderer"])
def test_editing_a_model_instance_keeps_its_foreign_key_and_m2m(library, how):
    dune, _, x, y = library
    Form = modelform_factory(Book, fields="__all__")
    if how == "renderer":
        Form.default_renderer = BootstrapFormRenderer()
        html = Form(instance=dune).render()
    else:
        html = draw('<c-bs-form form="{{ form }}" />', form=Form(instance=dune))
    posted = submit(html, title="Dune Messiah", tags=[str(x.pk), str(y.pk)])
    form = Form(posted, instance=dune)
    assert form.is_valid(), form.errors
    form.save()
    dune.refresh_from_db()
    assert dune.title == "Dune Messiah" and dune.author.name == "Bob"
    assert set(dune.tags.all()) == {x, y}


def test_model_formset_edits_deletes_and_adds_through_the_script(library):
    FormSet = modelformset_factory(Book, fields=("title",), extra=1, can_delete=True)
    html = draw(
        '<c-bs-formset formset="{{ formset }}" add="Add" />',
        formset=FormSet(queryset=Book.objects.order_by("pk")),
    )
    posted = submit(html, **{"form-0-title": "Dune 2", "form-1-DELETE": "on"})
    add_row(html, posted)
    posted["form-2-title"] = "Hyperion"  # the new row, as filled in
    assert "form-1-title" in posted and "form-1-id" in posted
    formset = FormSet(posted, queryset=Book.objects.order_by("pk"))
    assert formset.is_valid(), formset.errors
    formset.save()
    assert sorted(Book.objects.values_list("title", flat=True)) == ["Dune 2", "Hyperion"]


def test_unscripted_formset_deletes_with_its_visible_switch(library):
    FormSet = modelformset_factory(Book, fields=("title",), extra=0, can_delete=True)
    html = draw(
        '<c-bs-formset formset="{{ formset }}" />',
        formset=FormSet(queryset=Book.objects.order_by("pk")),
    )
    posted = submit(html, **{"form-0-DELETE": "on"})
    formset = FormSet(posted, queryset=Book.objects.order_by("pk"))
    assert formset.is_valid()
    formset.save()
    assert list(Book.objects.values_list("title", flat=True)) == ["Emma"]


def test_inline_formset_ties_new_rows_to_the_parent(library):
    dune, *_ = library
    Chapter.objects.create(book=dune, title="One")
    Inline = inlineformset_factory(Book, Chapter, fields=("title",), extra=0, can_delete=True)
    html = draw(
        '<c-bs-formset formset="{{ formset }}" variant="table" add="Add" />',
        formset=Inline(instance=dune),
    )
    posted = submit(html, **{"chapter_set-0-title": "Part one"})
    add_row(html, posted, "chapter_set")
    posted["chapter_set-1-title"] = "Two"
    formset = Inline(posted, instance=dune)
    assert formset.is_valid(), formset.errors
    formset.save()
    assert sorted(dune.chapter_set.values_list("title", flat=True)) == ["Part one", "Two"]


def test_invalid_submit_redraws_values_and_keeps_removed_rows_hidden(library):
    _, emma, *_ = library
    FormSet = modelformset_factory(Book, fields=("title",), extra=0, can_delete=True)
    html = draw(
        '<c-bs-formset formset="{{ formset }}" add="Add" />',
        formset=FormSet(queryset=Book.objects.order_by("pk")),
    )
    posted = submit(html, **{"form-0-title": "", "form-1-DELETE": "on"})
    bound = FormSet(posted, queryset=Book.objects.order_by("pk"))
    assert not bound.is_valid()
    again = draw('<c-bs-formset formset="{{ formset }}" add="Add" />', formset=bound)
    rows = re.findall(r"<div[^>]*data-formset-row(?!s)[^>]*>", again)
    assert ["hidden" in row for row in rows[:2]] == [False, True]
    assert "is-invalid" in again
    # What the user typed (and the row ids) survive the round trip.
    assert submit(again)["form-1-DELETE"] == "on" and submit(again)["form-1-id"] == str(emma.pk)


def test_initial_data_for_extra_forms_matches_djangos(db_models):
    FormSet = modelformset_factory(Book, fields=("title",), extra=2)
    html = draw(
        '<c-bs-formset formset="{{ formset }}" />',
        formset=FormSet(queryset=Book.objects.none(), initial=[{"title": "Prefilled"}]),
    )
    posted = submit(html)
    assert posted["form-0-title"] == "Prefilled" and posted["form-1-title"] == ""


def test_slot_without_a_form_component_can_still_post_the_row_id(library):
    FormSet = modelformset_factory(Book, fields=("title",), extra=0, can_delete=True)
    html = draw(
        """<c-bs-formset formset="{{ formset }}" add="Add">
        <c-bs-form-field name="title" />
        </c-bs-formset>""",
        formset=FormSet(queryset=Book.objects.order_by("pk")),
    )
    posted = submit(html, **{"form-0-title": "Changed"})
    formset = FormSet(posted, queryset=Book.objects.order_by("pk"))
    assert formset.is_valid(), formset.errors
    formset.save()
    assert Book.objects.get(title="Changed")
    assert Book.objects.count() == 2
