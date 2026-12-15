/*
 * Add and remove for <c-bs-formset add="...">.
 *
 * Markup contract (all rendered by the component, all overridable):
 *   [data-formset="<prefix>"]        the formset; carries data-max when max_num is set
 *   [data-formset-rows]              the element new rows are appended to
 *   [data-formset-row]               one form
 *   template[data-formset-template]  Django's empty_form, with __prefix__ in names and ids
 *   [data-formset-add]               adds a form; may sit outside the formset if its value
 *                                    is the formset's prefix
 *   [data-formset-remove]            removes the form it is inside
 *
 * Events, fired on the row and bubbling, for hooking your own widgets:
 *   formset:added    detail: { row, index }
 *   formset:removed  detail: { row, deleted }  deleted: marked DELETE rather than dropped
 */
(function () {
  "use strict";

  if (window.__citryFormset) return;
  window.__citryFormset = true;

  var PLACEHOLDER = "__prefix__";
  var FOCUSABLE = "input:not([type=hidden]):not([disabled]), select, textarea";

  /** The formset an add control belongs to: the one around it, or the one it names. */
  function formsetOf(control) {
    var around = control.closest("[data-formset]");
    if (around) return around;
    var prefix = control.getAttribute("data-formset-add");
    return prefix ? document.querySelector('[data-formset="' + CSS.escape(prefix) + '"]') : null;
  }

  function addControls(formset) {
    var prefix = formset.getAttribute("data-formset");
    var named = '[data-formset-add="' + CSS.escape(prefix) + '"]';
    return document.querySelectorAll(named);
  }

  /** Forms the user can still see: removed ones are only hidden, so Django can delete them. */
  function visibleRows(formset) {
    return formset.querySelectorAll("[data-formset-row]:not([hidden])");
  }

  function totalFormsInput(formset) {
    return formset.querySelector('input[name$="-TOTAL_FORMS"]');
  }

  /** Disables the add controls at max_num. Works for buttons and for links. */
  function refresh(formset) {
    var max = parseInt(formset.getAttribute("data-max"), 10);
    var full = max > 0 && visibleRows(formset).length >= max;
    addControls(formset).forEach(function (control) {
      control.disabled = full;
      control.classList.toggle("disabled", full);
      control.setAttribute("aria-disabled", full ? "true" : "false");
    });
  }

  function announce(row, name, detail) {
    row.dispatchEvent(new CustomEvent("formset:" + name, { bubbles: true, detail: detail }));
  }

  function addRow(formset) {
    var total = totalFormsInput(formset);
    var template = formset.querySelector("template[data-formset-template]");
    var holder = formset.querySelector("[data-formset-rows]");
    var index = parseInt(total.value, 10);

    holder.insertAdjacentHTML("beforeend", template.innerHTML.split(PLACEHOLDER).join(index));
    total.value = index + 1;

    var row = holder.lastElementChild;
    var first = row.querySelector(FOCUSABLE);
    if (first) first.focus();

    refresh(formset);
    announce(row, "added", { row: row, index: index });
  }

  /**
   * A removed form is marked DELETE and hidden, never dropped: Django deletes saved
   * ones, and ignores new ones, so a half-filled form cannot fail validation. Only a form
   * without a DELETE input (can_delete is off) is dropped, as Django treats it as empty.
   * Indexes are never renumbered.
   */
  function removeRow(formset, row) {
    var flag = row.querySelector('input[name$="-DELETE"]');
    if (flag) {
      flag.checked = true;
      row.hidden = true;
    } else {
      row.remove();
    }
    refresh(formset);
    announce(row, "removed", { row: row, deleted: Boolean(flag) });
  }

  document.querySelectorAll("[data-formset]").forEach(refresh);

  document.addEventListener("click", function (event) {
    var add = event.target.closest("[data-formset-add]");
    if (add) {
      event.preventDefault();
      var target = formsetOf(add);
      if (target && !add.disabled && add.getAttribute("aria-disabled") !== "true") addRow(target);
      return;
    }

    var remove = event.target.closest("[data-formset-remove]");
    if (remove) {
      event.preventDefault();
      var row = remove.closest("[data-formset-row]");
      if (row) removeRow(remove.closest("[data-formset]"), row);
    }
  });
})();
