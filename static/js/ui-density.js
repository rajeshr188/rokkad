/* One authenticated account preference; preserve the current forms and files. */
(() => {
  const modes = new Set(['guided', 'compact']);
  let mode = document.documentElement.dataset.uiDensity || 'guided';
  let saving = false;

  function render(scope = document, disclosures = false) {
    document.documentElement.dataset.uiDensity = mode;
    scope.querySelectorAll('[data-density-quick]').forEach(form => { form.hidden = false; });
    document.querySelectorAll('[data-density-mode]').forEach(button => {
      const selected = button.dataset.densityMode === mode;
      button.classList.toggle('active', selected);
      button.setAttribute('aria-pressed', String(selected));
    });
    document.querySelectorAll('[data-density-control] input[type="radio"][name="ui_density"]').forEach(input => {
      input.checked = input.value === mode;
    });
    if (disclosures) scope.querySelectorAll('details[data-guidance-disclosure]').forEach(details => {
      details.open = mode === 'guided';
    });
  }

  document.addEventListener('submit', async event => {
    const form = event.target.closest('form[data-density-control]');
    if (!form) return;
    event.preventDefault();
    if (saving) return;
    const data = new FormData(form, event.submitter);
    if (!modes.has(data.get('ui_density'))) return;
    saving = true;
    const buttons = document.querySelectorAll('[data-density-control] button');
    buttons.forEach(button => { button.disabled = true; });
    form.setAttribute('aria-busy', 'true');
    const status = form.querySelector('[data-density-status]');
    if (status) status.textContent = 'Saving application view…';
    try {
      const response = await fetch(form.action, {
        method: 'POST', body: data, credentials: 'same-origin',
        headers: {'Accept': 'application/json'},
      });
      if (!response.ok) throw new Error('save failed');
      const saved = await response.json();
      if (!modes.has(saved.ui_density)) throw new Error('invalid response');
      mode = saved.ui_density;
      render(document, true);
      if (status) status.textContent = 'Saved for your account.';
    } catch (_) {
      render();
      if (status) status.textContent = 'Could not save. Your previous view is unchanged; try again.';
    } finally {
      saving = false;
      buttons.forEach(button => { button.disabled = false; });
      form.removeAttribute('aria-busy');
    }
  });
  document.addEventListener('DOMContentLoaded', () => render());
  document.addEventListener('htmx:afterSwap', event => render(event.target, true));
  document.addEventListener('loan-entry:ready', () => {
    const editor = document.querySelector('[data-routine-loan-editor]');
    if (editor) render(editor, true);
  });
})();
