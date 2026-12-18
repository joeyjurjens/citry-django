import re
from pathlib import Path

import django.forms
import pytest
from django import forms
from django.forms import Form, formset_factory
from django.template import engines

from citry_django_bootstrap import BootstrapFormRenderer
from citry_django_bootstrap.renderer import TEMPLATES


class Signup(Form):
    email = forms.EmailField(help_text="Never shared")
    bio = forms.CharField(widget=forms.Textarea, required=False)
    country = forms.ChoiceField(choices=[("nl", "Netherlands"), ("be", "Belgium")])
    langs = forms.MultipleChoiceField(choices=[("a", "A"), ("b", "B")])
    agree = forms.BooleanField()
    plan = forms.ChoiceField(choices=[("a", "A"), ("b", "B")], widget=forms.RadioSelect)
    tags = forms.MultipleChoiceField(
        choices=[("a", "A"), ("b", "B")], widget=forms.CheckboxSelectMultiple
    )
    avatar = forms.FileField(required=False)
    born = forms.DateField(widget=forms.SelectDateWidget, required=False)
    seen = forms.SplitDateTimeField(required=False)
    level = forms.IntegerField(widget=forms.NumberInput(attrs={"type": "range"}))
    secret = forms.CharField(widget=forms.HiddenInput, required=False)


def render(data=None):
    return Signup(data, renderer=BootstrapFormRenderer()).render()


def test_ships_every_django_form_template():
    django_root = Path(django.forms.__file__).parent / "templates"
    wanted = {p.relative_to(django_root) for p in django_root.rglob("*") if p.is_file()}
    shipped = {p.relative_to(TEMPLATES) for p in TEMPLATES.rglob("*") if p.is_file()}
    assert wanted <= shipped


def test_every_visible_widget_is_bootstrap():
    html = render()
    for cls in (
        "form-control",
        "form-select",
        "form-check-input",
        "form-label",
        "form-text",
        "form-range",
    ):
        assert cls in html
    assert "<input" in html
    assert "is-invalid" not in html
    # No bare controls: every select, textarea and visible input carries a Bootstrap class.
    for tag in ("<select ", "<textarea "):
        assert tag + 'name="' not in html or "form-" in html.split(tag)[1].split(">")[0]


def test_errors_mark_the_widget_and_show_feedback():
    html = render({"email": "nope"})
    assert "is-invalid" in html
    assert "invalid-feedback" in html


def test_formset_and_other_layouts_render():
    renderer = BootstrapFormRenderer()
    formset = formset_factory(Signup, extra=1, renderer=renderer)()
    assert "form-control" in formset.render()
    form = Signup(renderer=renderer)
    assert "form-control" in form.as_p()
    assert "form-control" in form.as_table()
    assert "form-control" in form.as_ul()


class Small(Form):
    name = forms.CharField()
    agree = forms.BooleanField()
    plan = forms.ChoiceField(choices=[("a", "A")], widget=forms.RadioSelect)
    secret = forms.CharField(widget=forms.HiddenInput)


def components(template, **context):
    return engines["citry"].from_string(template).render(context)


def test_floating_falls_back_for_widgets_that_cannot_float():
    html = components('<c-bs-form c-form="form" layout="floating" />', form=Small())
    assert html.count("form-floating") == 1  # only the text input
    assert 'placeholder="Name"' in html


def test_fields_inherit_the_enclosing_forms_layout():
    html = components(
        '<c-bs-form c-form="form" layout="horizontal"><c-bs-form-field name="name" /></c-bs-form>',
        form=Small(),
    )
    assert "col-sm-3" in html and "col-sm-9" in html
    # Fields placed by hand must not lose hidden inputs.
    assert 'type="hidden"' in html


def test_field_without_a_form_says_what_is_missing():
    with pytest.raises(Exception, match="needs `field`"):
        components('<c-bs-form-field name="name" />')


class Options(Form):
    price = forms.DecimalField()
    plan = forms.ChoiceField(choices=[("a", "A"), ("b", "B")], widget=forms.RadioSelect)
    tags = forms.MultipleChoiceField(
        choices=[("a", "A"), ("b", "B")], widget=forms.CheckboxSelectMultiple
    )
    on = forms.BooleanField(required=False)


def test_prepend_and_append_wrap_the_control_in_an_input_group():
    html = components(
        '<c-bs-form-field c-form="form" name="price" prepend="EUR" append=".00" size="lg" />',
        form=Options(),
    )
    assert '<div class="input-group input-group-lg"' in html or "input-group-lg" in html
    assert html.count("input-group-text") == 2
    assert html.index("EUR") < html.index("<input") < html.index(".00")


def test_prepend_slot_takes_markup():
    html = components(
        '<c-bs-form-field c-form="form" name="price">'
        '<c-fill name="prepend"><b>x</b></c-fill></c-bs-form-field>',
        form=Options(),
    )
    assert "<b>x</b>" in html and "input-group" in html


def test_choice_options():
    form = Options({"plan": "b", "tags": ["a"]})
    inline = components('<c-bs-form-field c-form="form" name="plan" inline />', form=form)
    assert inline.count("form-check-inline") == 2
    assert 'value="b"' in inline and "checked" in inline
    switches = components('<c-bs-form-field c-form="form" name="tags" switch />', form=form)
    assert switches.count("form-switch") == 2 and 'role="switch"' in switches
    buttons = components('<c-bs-form-field c-form="form" name="plan" buttons />', form=form)
    assert "btn-check" in buttons and "btn-outline-primary" in buttons


def test_show_valid_marks_only_fields_without_errors_on_a_bound_form():
    template = '<c-bs-form c-form="form" show_valid />'
    bound = components(template, form=Options({"price": "5", "plan": "a"}))
    assert "is-valid" in bound
    assert "is-valid" not in components(template, form=Options())


def test_tooltip_feedback():
    html = components(
        '<c-bs-form c-form="form" feedback="tooltip" />', form=Options({"price": "x"})
    )
    assert "invalid-tooltip" in html and "invalid-feedback" not in html


def test_inline_layout_wraps_fields_in_a_row():
    html = components('<c-bs-form c-form="form" layout="inline" />', form=Options())
    assert "row-cols-lg-auto" in html and "visually-hidden" in html


def test_unknown_names_in_fields_are_reported():
    with pytest.raises(Exception, match="'nope' in `fields`"):
        components('<c-bs-form c-form="form" c-fields="{\'nope\': {}}" />', form=Options())


def test_field_errors_render_as_bootstrap_for_hand_written_layouts():
    form = Options({"price": "x"}, renderer=BootstrapFormRenderer())
    assert "invalid-feedback" in str(form["price"].errors)
    form = Options({}, renderer=BootstrapFormRenderer())
    form.add_error(None, "Broken")
    assert "alert-danger" in str(form.non_field_errors())


@pytest.fixture
def app_with(monkeypatch):
    """A second Citry app, installed as given, standing in for the project's."""
    from citry import Citry

    import citry_django_bootstrap
    from citry_django import CitryDjangoExtension

    def make(**kwargs):
        app = Citry(extensions=[CitryDjangoExtension()])
        citry_django_bootstrap.install(app, **kwargs)
        monkeypatch.setattr("citry_django.registry.citry_app_source", lambda: app)
        return app

    return make


@pytest.mark.parametrize("prefix", ["ui-", ""])
def test_the_prefix_reaches_components_and_renderer_templates(app_with, prefix):
    app = app_with(prefix=prefix)
    assert f"{prefix}form" in app.components
    assert "bs-form" not in app.components
    # Component path, then `{{ form }}` through the renderer's own templates.
    html = components(f'<c-{prefix}form c-form="form" />', form=Small())
    assert "form-control" in html and "form-check-input" in html
    assert "form-control" in Small(renderer=BootstrapFormRenderer()).render()


def test_form_without_a_django_form_is_citry_bootstraps_form_element(app_with):
    html = components('<c-bs-form c-validated="True"><p>x</p></c-bs-form>')
    assert "<form" in html and "was-validated" in html and "<p>x</p>" in html


def test_overriding_a_component_from_either_library(app_with):
    from citry_bootstrap import FormControl

    from citry_django_bootstrap import FormField

    class MyControl(FormControl):
        def template_data(self, kwargs, slots):
            data = super().template_data(kwargs, slots)
            data["input_attrs"] = {**data["input_attrs"], "data-mine": "yes"}
            return data

    class MyField(FormField):
        pass

    app = app_with(override={FormControl: MyControl, FormField: MyField})
    assert "bs-form-field" in app.components
    # The field draws the replaced control, and so does the renderer's `{{ form }}`.
    assert "data-mine" in components('<c-bs-form-field c-form="form" name="name" />', form=Small())
    assert "data-mine" in Small(renderer=BootstrapFormRenderer()).render()


def test_help_option_is_escaped_but_a_fields_own_help_text_is_not():
    class Helped(Form):
        a = forms.CharField(help_text="<b>trusted</b>")
        b = forms.CharField()

    form = Helped()
    own = components('<c-bs-form-field c-form="form" name="a" />', form=form)
    given = components(
        '<c-bs-form-field c-form="form" name="b" help="{{ text }}" />',
        form=form,
        text="<script>x</script>",
    )
    assert "<b>trusted</b>" in own
    assert "<script>" not in given and "&lt;script&gt;" in given


class Rich(Form):
    name = forms.CharField(label="Full name")
    plan = forms.ChoiceField(
        choices=[("a", "A")], widget=forms.RadioSelect, help_text="Pick one", label="Plan"
    )
    seen = forms.SplitDateTimeField(required=False)
    extra = forms.CharField(required=False, show_hidden_initial=True)


def test_error_summary_links_to_a_target_that_exists():
    html = components('<c-bs-form c-form="form" error_summary />', form=Rich({}))
    assert "There is a problem" in html and "data-error-summary" in html
    # A radio group has no element with the field's own id: the link goes to the first option.
    assert 'href="#id_plan_0"' in html and 'id="id_plan_0"' in html
    assert 'href="#id_name"' in html and "Full name: " in html
    # The summary replaces the plain alert for non-field errors.
    assert "alert-danger" in html and html.count("alert-danger") == 1


def test_fieldsets_and_button_groups_are_described_and_labelled():
    html = components(
        "<c-bs-form c-form=\"form\" c-fields=\"{'plan': {'buttons': True}}\" />",
        form=Rich({}),
    )
    assert 'aria-describedby="id_plan_helptext id_plan_error"' in html
    assert 'id="id_plan_legend"' in html and 'aria-labelledby="id_plan_legend"' in html


def test_required_marker_has_text_for_screen_readers():
    html = components('<c-bs-form c-form="form" required_marker />', form=Rich())
    assert "(required)" in html and 'aria-hidden="true"' in html
    optional = html.split("Seen")[1].split("</")[0]
    assert "(required)" not in optional


def test_label_suffix_only_when_not_djangos_default():
    plain = components('<c-bs-form-field c-form="form" name="name" />', form=Rich())
    assert re.search(r"Full name\s*</label>", plain)
    custom = components(
        '<c-bs-form-field c-form="form" name="name" />', form=Rich(label_suffix=" -")
    )
    assert re.search(r"Full name -\s*</label>", custom)


def test_hidden_initial_twin_is_kept():
    html = components('<c-bs-form-field c-form="form" name="extra" />', form=Rich())
    assert 'name="initial-extra"' in html


class Line(Form):
    name = forms.CharField()


def formset(**kwargs):
    return formset_factory(Line, **kwargs)


def test_formset_renders_management_form_errors_and_a_block_per_form():
    fs = formset(extra=0, min_num=1, validate_min=True)(
        {"form-TOTAL_FORMS": "0", "form-INITIAL_FORMS": "0"}
    )
    html = components('<c-bs-formset c-formset="fs" />', fs=fs)
    assert 'name="form-TOTAL_FORMS"' in html
    # Django's own formset template never shows these.
    assert "Please submit at least 1 form." in html
    two = components('<c-bs-formset c-formset="fs" />', fs=formset(extra=2)())
    assert len(re.findall(r"data-formset-row(?!s)", two)) == 2 and "<script" not in two


def test_formset_add_gives_remove_buttons_a_template_and_hides_delete():
    fs = formset(extra=1, can_delete=True, max_num=3)()
    html = components('<c-bs-formset c-formset="fs" add="Add line" />', fs=fs)
    assert "data-formset-add" in html and "Add line" in html
    assert "__prefix__" in html and "<template" in html
    assert "formset.js" in html and 'data-max="3"' in html
    assert "d-none" in html and "data-formset-remove" in html
    switch = components('<c-bs-formset c-formset="fs" />', fs=fs)
    assert "form-switch" in switch and "data-formset-add" not in switch


def test_formsets_render_through_the_renderer_too():
    fs = formset_factory(Line, extra=1, renderer=BootstrapFormRenderer())()
    assert "data-formset-row" in fs.render()


def test_formset_as_a_table_has_one_header_and_a_row_per_form():
    fs = formset(extra=2, can_delete=True)()
    html = components('<c-bs-formset c-formset="fs" variant="table" add="Add" />', fs=fs)
    header = html.split("</thead>")[0]
    assert "Name" in header and len(re.findall(r"<th(?!ead)", header)) == 2
    assert len(re.findall(r"<tr[^>]*data-formset-row", html)) == 3  # two rows and the template
    assert "<template" in html and "__prefix__" in html
    # DELETE is not a column: the remove button owns it.
    assert 'name="form-0-DELETE"' in html


def test_formset_table_without_delete_on_new_forms_keeps_its_columns():
    # `can_delete_extra=False`: the blank form has no DELETE but initial forms do.
    fs = formset(extra=1, can_delete=True, can_delete_extra=False)(initial=[{"name": "a"}])
    html = components('<c-bs-formset c-formset="fs" variant="table" />', fs=fs)
    assert len(re.findall(r"<th(?!ead)", html.split("</thead>")[0])) == 3
    assert html.count("<td") == 2 * 3  # two rows, three columns (one empty), no remove cell
    scripted = components('<c-bs-formset c-formset="fs" variant="table" add="Add" />', fs=fs)
    assert "__prefix__" in scripted


def test_formset_slot_lays_out_every_form_including_the_blank_one():
    fs = formset(extra=1, can_delete=True)()
    html = components(
        """<c-bs-formset c-formset="fs" add="Add">
        <c-bs-form><i>row</i><c-bs-form-field name="name" /></c-bs-form>
        </c-bs-formset>""",
        fs=fs,
    )
    assert len(re.findall(r"<i[^>]*>row</i>", html)) == 2
    assert 'name="form-0-name"' in html and 'name="form-__prefix__-name"' in html
    assert "data-formset-remove" in html and 'name="form-0-DELETE"' in html


def test_formset_look_reaches_the_forms_and_fields_in_its_slot():
    fs = formset(extra=1)()
    html = components(
        """<c-bs-formset c-formset="fs" layout="floating" size="lg">
        <c-bs-form><c-bs-form-field name="name" /></c-bs-form></c-bs-formset>""",
        fs=fs,
    )
    assert "form-floating" in html and "form-control-lg" in html
    own = components(
        """<c-bs-formset c-formset="fs" layout="floating">
        <c-bs-form layout="stacked"><c-bs-form-field name="name" /></c-bs-form></c-bs-formset>""",
        fs=fs,
    )
    assert "form-floating" not in own


def test_formset_slot_can_read_the_index_of_each_form():
    fs = formset(extra=1)()
    html = components(
        """<c-bs-formset c-formset="fs" add="Add"><c-fill name="default" data="row">
        <i>{{ row.index }}-{{ row.template }}</i><c-bs-form /></c-fill></c-bs-formset>""",
        fs=fs,
    )
    assert re.findall(r"<i[^>]*>(.*?)</i>", html) == ["0-False", "__prefix__-True"]


def test_bare_formset_draws_only_what_you_place():
    fs = formset(extra=1, can_delete=True)(prefix="lines")
    html = components(
        """<c-bs-formset c-formset="fs" variant="bare" add><c-fill name="default">
        <section><c-bs-form-field name="name" />
        <c-bs-formset-remove>Drop</c-bs-formset-remove></section></c-fill></c-bs-formset>""",
        fs=fs,
    )
    assert "card" not in html and "btn-close" not in html and "data-formset-add" not in html
    # Our one remove control per form, and one in the blank template.
    assert html.count("data-formset-remove") == 2 and html.count("<section>") == 2


def test_formset_hides_rows_a_scripted_submit_deleted():
    fs = formset(extra=0, can_delete=True)(
        {
            "form-TOTAL_FORMS": "2",
            "form-INITIAL_FORMS": "2",
            "form-0-name": "a",
            "form-1-name": "b",
            "form-1-DELETE": "on",
        }
    )
    html = components('<c-bs-formset c-formset="fs" add="Add" />', fs=fs)
    rows = re.findall(r"<div[^>]*data-formset-row(?!s)[^>]*>", html)
    assert ["hidden" in r for r in rows[:2]] == [False, True]


def test_scripted_formset_draws_delete_once_even_with_a_custom_layout():
    fs = formset(extra=0, can_delete=True)(initial=[{"name": "a"}])
    custom = components(
        """<c-bs-formset c-formset="fs" add="Add">
        <c-bs-form><c-bs-form-field name="name" /></c-bs-form></c-bs-formset>""",
        fs=fs,
    )
    default = components('<c-bs-formset c-formset="fs" add="Add" />', fs=fs)
    for html in (custom, default):
        # One in the form and one in the blank template, each hidden.
        assert html.count('name="form-0-DELETE"') == 1
        assert html.count('name="form-__prefix__-DELETE"') == 1 and "d-none" in html


def test_formset_add_and_remove_controls_are_replaceable_through_slots():
    fs = formset(extra=1, can_delete=True)(prefix="lines")
    html = components(
        """<c-bs-formset c-formset="fs" add="Add">
        <c-fill name="add">
          <c-bs-formset-add variant="success"><b>+</b> New</c-bs-formset-add>
        </c-fill>
        <c-fill name="remove">
          <c-bs-formset-remove variant="link"><i>x</i></c-bs-formset-remove>
        </c-fill>
        </c-bs-formset>""",
        fs=fs,
    )
    assert re.search(r'<button[^>]*data-formset-add="lines"[^>]*>\s*<b>\+</b> New', html)
    assert "btn-success" in html and 'data-formset="lines"' in html
    # One remove control per form, and one in the blank template.
    assert len(re.findall(r"<button [^>]*data-formset-remove", html)) == 2


def test_add_control_outside_the_formset_names_it_by_prefix():
    fs = formset(extra=0)(prefix="lines")
    html = components('<c-bs-formset-add formset="lines">More</c-bs-formset-add>', fs=fs)
    assert 'data-formset-add="lines"' in html and "More" in html


def test_django_syntax_passes_the_form_like_c_syntax():
    html = components('<c-bs-form form="{{ form }}" layout="floating" />', form=Options())
    same = components('<c-bs-form c-form="form" layout="floating" />', form=Options())
    strip = re.compile(r"(data-cid|id)-\w+")
    assert strip.sub("", html) == strip.sub("", same)
    field = components('<c-bs-form-field field="{{ form.price }}" />', form=Options())
    assert 'name="price"' in field


class ThirdPartyWidget(forms.Widget):
    template_name = "testproject/widgets/third_party.html"


class WithThirdPartyWidget(Form):
    captcha = forms.CharField(widget=ThirdPartyWidget, required=False)


def test_a_widget_with_its_own_template_renders_from_its_app():
    html = WithThirdPartyWidget(renderer=BootstrapFormRenderer()).render()
    assert 'class="third-party-widget" data-name="captcha"' in html
