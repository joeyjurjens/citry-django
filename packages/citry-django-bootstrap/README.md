# citry-django-bootstrap

Django forms, drawn with [citry-bootstrap] components. Every Django field,
widget and formset is covered, and Bootstrap's own form features (floating
labels, input groups, switches, toggle buttons, validation feedback) are one
option away.

## Contents

- [Install](#install)
- [Render a form like in Django](#render-a-form-like-in-django)
- [Components, for more control](#components-for-more-control)
  - [Layouts](#layouts) / [Per-field options](#per-field-options) / [Placing fields yourself](#placing-fields-yourself)
  - [Checkboxes and radios](#checkboxes-and-radios) / [Input groups](#input-groups) / [Validation](#validation)
- [Formsets](#formsets)
- [Accessibility](#accessibility)
- [Prefix and replacing components](#prefix-and-replacing-components)
- [Reference](#reference)

## Install

```python
# your Citry app
import citry_django_bootstrap

citry_django_bootstrap.install(app)  # also installs citry-bootstrap
```

```python
# settings.py
INSTALLED_APPS = [..., "citry_django_bootstrap"]  # only for formset add/remove: one static script
FORM_RENDERER = "citry_django_bootstrap.BootstrapFormRenderer"
```

## Render a form like in Django

With `FORM_RENDERER` set, nothing changes in your templates or views. Every form
Django draws is Bootstrap, including third-party and admin-less ones:

```html
<form method="post">{% csrf_token %}
  {{ form }}                       {# or {{ form.as_p }}, {{ form.as_div }}, {{ form.as_table }} #}
  <button class="btn btn-primary">Save</button>
</form>
```

`{{ formset }}` works the same, and so does `{{ field.as_field_group }}`. Every
widget is drawn as a Bootstrap control, errors are marked `is-invalid` and
shown as `invalid-feedback`, and non-field errors become an alert.

Per-field rendering works too. `{{ form.email }}` is the Bootstrap input, and
the label, help text and errors are Bootstrap markup:

```html
{{ form.email.label_tag }}
{{ form.email }}
<div class="form-text">{{ form.email.help_text }}</div>
{{ form.email.errors }}
```

`{{ form.email.as_field_group }}` is the whole group.

### Defaults

Subclass the renderer to set a layout for every form, or pass one to a single
form (`MyForm(renderer=MyRenderer())`, or `default_renderer` on the class):

```python
from citry_django_bootstrap import BootstrapFormRenderer


class MyRenderer(BootstrapFormRenderer):
    layout = "floating"  # stacked (default), floating, horizontal, inline
    size = "lg"  # sm or lg
    label_cols = 3  # label width out of 12, for horizontal
```

### Renderer or components?

The renderer decides how Django draws `{{ form }}`, `{{ formset }}` and widgets.
It is the way to go when you want Django's own API with Bootstrap output.

The components (below) are what you write in a template when you want options
the renderer has no place for: per-field switches or addons, an error
summary, your own markup between fields. They do not read `FORM_RENDERER`: they
always draw widgets with `BootstrapFormRenderer`, so they behave the same
whichever renderer is configured, and the renderer is itself built from them.
Use both in one project freely.

## Components, for more control

Pass Python values with `c-` or with `{{ }}`; the two are the same. Use
whichever you prefer:

```html
<!-- Citry syntax -->
<form method="post">{% csrf_token %}
  <c-bs-form c-form="form" layout="floating" />
  <c-bs-button type="submit">Save</c-bs-button>
</form>

<!-- Django syntax -->
<form method="post">{% csrf_token %}
  <c-bs-form form="{{ form }}" layout="floating" />
  <c-bs-button type="submit">Save</c-bs-button>
</form>
```

Literals such as dicts and numbers (`c-fields="{...}"`, `c-gutter="3"`) are
written with `c-`; the examples below show both spellings where they differ.

### Layouts

```html
<c-bs-form c-form="form" layout="floating" size="lg" />
<c-bs-form form="{{ form }}" layout="floating" size="lg" />
```

| `layout`     | What you get |
|--------------|--------------|
| `stacked`    | Label above the control (default). |
| `floating`   | Floating labels. Widgets Bootstrap can't float (checkboxes, radios, files, ranges, colours, multi-selects, multi-widgets) stack instead. |
| `horizontal` | Label left, control right. `label_cols` (default 3) sets the label width out of 12. |
| `inline`     | One row of auto-sized fields; labels become placeholders and `visually-hidden` labels. Rows wrap from the `lg` breakpoint. |

`size` is `sm` or `lg` and applies to controls and, in `horizontal`, labels.

Non-field errors and hidden fields are always rendered, wherever you put the
fields.

### Per-field options

`fields` takes the options for particular fields, by name, so you never leave
the one-line form:

```html
<c-bs-form c-form="form"
  c-fields="{'agree': {'switch': True}, 'price': {'prepend': 'EUR', 'append': '.00'}}" />
```

Unknown field names raise an error that lists the form's fields.

### Placing fields yourself

Fill the form's slot. Fields inside inherit its `layout`, `size`,
`label_cols`, `feedback` and `show_valid`, and find the form on their own:

```html
<c-bs-form c-form="form" layout="floating">
  <c-bs-row c-gutter="3">
    <c-bs-col c-md="6"><c-bs-form-field name="first_name" /></c-bs-col>
    <c-bs-col c-md="6"><c-bs-form-field name="last_name" /></c-bs-col>
  </c-bs-row>
  <c-bs-form-field name="email" label="Work email" help="We never share it" />
</c-bs-form>
```

A field can stand alone with `c-form="form" name="email"`, or take a bound
field:

```html
<c-bs-form-field c-field="form.email" />
<c-bs-form-field field="{{ form.email }}" />
```

| Option | |
|---|---|
| `label`, `help` | Replace the field's label and help text. |
| `hide_label` | Keep the label for screen readers only. |
| `layout`, `size`, `label_cols` | Override the form's. |
| `widget_attrs` | Extra attributes on the widget: `c-widget_attrs="{'placeholder': 'Name'}"`. |
| `attrs` | Extra attributes on the wrapping element. |

### Checkboxes and radios

```html
<c-bs-form-field name="newsletter" switch />      <!-- a single checkbox as a switch -->
<c-bs-form-field name="size" inline />            <!-- RadioSelect, side by side -->
<c-bs-form-field name="extras" switch reverse />  <!-- CheckboxSelectMultiple -->
<c-bs-form-field name="alignment" buttons />      <!-- toggle buttons -->
<c-bs-form-field name="features" buttons="success" />
```

`buttons` takes a variant (`True` means `primary`); the buttons are outlined, as
in Bootstrap's docs. Grouped choices keep their group headings.

### Input groups

```html
<c-bs-form-field name="price" prepend="EUR" append=".00" />
```

For anything richer than text, use the `prepend` and `append` slots:

```html
<c-bs-form-field name="query">
  <c-fill name="append"><c-bs-button variant="primary">Search</c-bs-button></c-fill>
</c-bs-form-field>
```

Addons work with `size` and with floating labels.

### Validation

Fields with errors get `is-invalid` and their messages. Two options on the
form (or a field):

- `feedback="tooltip"` shows messages as Bootstrap tooltips.
- `show_valid` marks the fields that passed with `is-valid`, once the form is
  bound.

Help text and errors are wired to the control with `aria-describedby`.

## Formsets

`{{ formset }}` with the renderer gives every form as a Bootstrap block. The
component adds what Django's formset template lacks: `non_form_errors`, add and
remove buttons, a table variant and your own layout.

```html
<c-bs-formset c-formset="formset" add="Add item" />
<c-bs-formset formset="{{ formset }}" add="Add item" />
```

It renders the management form, `non_form_errors`, and one block per form, with
the same options as a form (`layout`, `size`, `fields`,
`required_marker`, ...). `variant` is `card` (default), `plain`, or `table`: one
row per form under a shared header.

### Add and remove

- Without `add` the formset needs no JavaScript, and `DELETE` is a visible switch.
- With `add`, each form gets a remove button, `DELETE` is hidden, and the "Add"
  button clones Django's own `empty_form`. The blank form goes through exactly
  the same markup as the others, so existing and new forms always look alike.
- Removing never renumbers. A removed form is marked `DELETE` and hidden, so
  Django deletes a saved one and ignores a new one. Without `can_delete` only new
  forms can be removed, and they are dropped. After a failed submit, removed rows
  stay hidden.

### Your own layout

Put what each form looks like inside the formset. `<c-bs-form>` without `form`
takes the form of each row, including the blank one that "Add" clones, and
`<c-bs-form-field>` works the same way. Hidden inputs (the `id` of a model form)
and `DELETE` are drawn for you, so any markup works:

```html
<c-bs-formset c-formset="formset" add="Add item">
  <c-bs-form layout="floating">
    <c-bs-row c-gutter="2">
      <c-bs-col c-md="8"><c-bs-form-field name="name" /></c-bs-col>
      <c-bs-col c-md="4"><c-bs-form-field name="quantity" /></c-bs-col>
    </c-bs-row>
  </c-bs-form>
</c-bs-formset>
```

The card and the remove button stay around it. The look you set on the formset
(`layout`, `size`, `label_cols`, `feedback`, `show_valid`, `required_marker`)
reaches every form and field inside; `<c-bs-form>` and `<c-bs-form-field>`
can still override it. To use the form's position (a heading such as "Item 1",
or telling the blank form apart), take the slot's data:

```html
<c-fill name="default" data="row">
  <h6>Item {{ row.index }}</h6>   <!-- row.template is true for the blank form -->
  <c-bs-form />
</c-fill>
```

The slot does not apply to `variant="table"`, whose columns come from the form's
fields. `fields` shapes those cells and the card layouts the same way
they do for a form.

### Model forms and model formsets

Nothing special is needed. `ModelForm`, `modelformset_factory` and
`inlineformset_factory` render like any other form, and the hidden `id` and
parent key are posted with each row, so editing, deleting and adding records
works as in Django:

```python
BookFormSet = modelformset_factory(Book, fields=("title", "author"), extra=0, can_delete=True)


def edit(request):
    formset = BookFormSet(request.POST or None, queryset=Book.objects.order_by("title"))
    if request.method == "POST" and formset.is_valid():
        formset.save()
        return redirect("books")
    return render(request, "books.html", {"formset": formset})
```

```html
<form method="post">{% csrf_token %}
  <c-bs-formset c-formset="formset" add="Add book" />
  <button class="btn btn-primary">Save</button>
</form>
```

Forms with an `instance` show its values, a foreign key or many-to-many field
keeps what is selected, and a failed submit shows what the user typed with the
errors; removed rows stay removed. An inline formset's rows are tied to the
parent when you call `save()`, including rows added in the browser.

### The Add and Remove controls

`<c-bs-formset-add>` and `<c-bs-formset-remove>` are the built-in controls.
Fill the formset's `add` and `remove` slots to change them: they take a
`variant` and any content, such as an icon. Without content, remove is a close
button.

```html
<c-bs-formset c-formset="formset" add="Add item">
  <c-fill name="add">
    <c-bs-formset-add variant="primary"><i class="bi bi-plus-lg"></i> Add item</c-bs-formset-add>
  </c-fill>
  <c-fill name="remove">
    <c-bs-formset-remove label="Remove item"><i class="bi bi-trash"></i></c-bs-formset-remove>
  </c-fill>
</c-bs-formset>
```

`<c-bs-formset-add>` also works outside the formset, naming it by prefix
(`prefix="lines"` on the formset, `"form"` by default):

```html
<c-bs-formset-add formset="lines" variant="link">Add a line</c-bs-formset-add>
```

When you fill `add` or `remove`, wrap the form layout in `<c-fill name="default">`
as well: fills and bare content cannot be mixed.

Both only carry `data-` attributes, so any element with `data-formset-add="lines"`
or `data-formset-remove` works. At `max_num` an add control gets `disabled`,
`aria-disabled` and Bootstrap's `disabled` class.

### Full control of a form

`variant="bare"` draws nothing around a form: no card, no spacing, no remove
button, no Add button. You place the controls yourself, anywhere in the form's
markup and anywhere on the page. Pass `add` so the formset is scripted:

```html
<c-bs-formset c-formset="formset" variant="bare" add>
  <c-fill name="default" data="row">
    <section class="row align-items-center border-bottom py-2">
      <h6 class="col-auto">Item {{ row.index }}</h6>
      <div class="col"><c-bs-form><c-bs-form-field name="name" hide_label /></c-bs-form></div>
      <div class="col-auto"><c-bs-formset-remove>Drop</c-bs-formset-remove></div>
    </section>
  </c-fill>
</c-bs-formset>

<c-bs-formset-add formset="formset" variant="primary">New item</c-bs-formset-add>
```


The script fires `formset:added` (`detail.row`, `detail.index`) and
`formset:removed` (`detail.row`, `detail.deleted`) on the row, bubbling, for
initialising your own widgets in a new form:

```js
document.addEventListener("formset:added", (event) => initDatepickers(event.detail.row));
```

### Formset settings

| Setting | What happens |
|---|---|
| `extra`, `min_num`, `max_num` | Forms render as Django builds them. "Add" stops at `max_num`. |
| `validate_min`, `validate_max` | The error is `non_form_errors`, shown above the forms. |
| `can_delete` | A visible switch, or hidden behind the remove button with `add`. |
| `can_delete_extra=False` | New forms have no `DELETE`; the table keeps its columns and removing a new form just drops it. |
| `can_order` | `ORDER` is an ordinary number field (column in the table). |
| `prefix`, `form_kwargs` | Passed through; the blank form uses the prefix. |
| `initial` | Fills the extra forms, as in Django. The blank form for "Add" is Django's `empty_form`, which ignores it. |
| `deletion_widget`, `ordering_widget` | Drawn as given. |

## Accessibility

- Controls get `aria-invalid` and `aria-describedby` for help text and errors;
  radio and checkbox groups get the same on their `<fieldset>`, and toggle-button
  groups are labelled by the legend.
- `required_marker` adds an asterisk with visually-hidden "(required)" text.
- `error_summary` lists every error at the top, each linking to its control (the
  first option for a radio group), and takes focus on load:

  ```html
  <c-bs-form c-form="form" error_summary required_marker />
  ```

- Labels use Django's `label_suffix` only when you set one other than its default `:`.
  `required_css_class` and `error_css_class` are applied to the field's wrapper.

## Prefix and replacing components

`install` takes what `citry_bootstrap.install` takes, and passes it on:

```python
citry_django_bootstrap.install(app, prefix="ui-")  # <c-ui-form>, <c-ui-button>, ...
citry_django_bootstrap.install(app, prefix="")  # <c-form>, <c-button>, ...
citry_django_bootstrap.install(app, override={FormControl: MyControl, FormField: MyField})
```

The renderer's templates follow the prefix, and a replaced component is what
the fields, `{{ form }}` and `as_field_group` all draw, whichever library it
came from.

## Reference

`<c-bs-form>`: `form`, `layout`, `size`, `label_cols`, `feedback`,
`show_valid`, `required_marker`, `error_summary`, `fields`.

`<c-bs-formset>`: `formset`, `variant` (`card`, `plain`, `table`, `bare`),
`add` (turns on the controls and the script; a string is the button's label),
`fields`, plus the look options of a form. Slots: the form's layout (default),
`add`, `remove`.

`<c-bs-formset-add>`: `formset` (needed outside a formset), `variant`.
`<c-bs-formset-remove>`: `label`, `variant`. Both take content.

`<c-bs-form-field>`: `form`, `name`, `field`, `layout`, `size`, `label_cols`,
`feedback`, `show_valid`, `required_marker`, `label`, `help`, `hide_label`, `switch`, `inline`,
`reverse`, `buttons`, `prepend`, `append`, `widget_attrs`, `attrs`; slots
`prepend` and `append`.

Every widget is drawn by Django's widget templates, which this package ships
and which are made of citry-bootstrap components, so custom widgets keep
working.

### Replacing a part

A field is put together from small components, and each can be replaced with
`install(app, override={...})`, like the ones from citry-bootstrap:

| Component | Draws |
|---|---|
| `FormField` | One field: label, control, help text and errors |
| `FormFieldGroup` | A control with input-group addons or a floating label around it |
| `FormFieldNotes` | Help text and errors |
| `FormErrorSummary` | The error summary |

Subclass one, change what you need, and every form, formset, `{{ form }}` and
`as_field_group` draws with it.

[citry-bootstrap]: https://github.com/joeyjurjens/citry-bootstrap
