/* Pending-request feedback only. Durable duplicate protection belongs on the server. */
(() => {
  if (window.rokkadSubmitGuardReady) return;
  window.rokkadSubmitGuardReady = true;
  const pending = new Map();
  const requests = new Map();
  const optedOut = (form, submitter) => form.dataset.submitGuard === 'off'
    || submitter?.dataset.submitGuard === 'off';
  const submitControls = form => [...form.elements].filter(element =>
    ['BUTTON', 'INPUT'].includes(element.tagName) && ['submit', 'image'].includes(element.type));

  function reset(form) {
    const state = pending.get(form);
    if (!state) return;
    state.controls.forEach(([control, disabled]) => { control.disabled = disabled; });
    if (state.busy === null) form.removeAttribute('aria-busy');
    else form.setAttribute('aria-busy', state.busy);
    state.action?.remove();
    state.status.remove();
    pending.delete(form);
  }

  function lock(form, submitter, native) {
    const state = {controls: submitControls(form).map(control => [control, control.disabled]),
      busy: form.getAttribute('aria-busy'), action: null, status: document.createElement('p')};
    // Native entry-list construction follows the submit event. Disabled buttons
    // are omitted, so retain the chosen name/value in its original document order.
    // HTMX has already captured the entry list before beforeRequest.
    if (native && submitter?.name && !submitter.disabled) {
      const action = document.createElement('input');
      action.type = 'hidden'; action.name = submitter.name; action.value = submitter.value;
      if (submitter.hasAttribute('form')) action.setAttribute('form', submitter.getAttribute('form'));
      submitter.insertAdjacentElement('beforebegin', action);
      state.action = action;
    }
    state.status.className = 'form-text';
    state.status.setAttribute('role', 'status');
    state.status.setAttribute('aria-live', 'polite');
    state.status.setAttribute('data-submit-status', '');
    state.status.textContent = 'Submitting… Please wait.';
    form.append(state.status);
    form.setAttribute('aria-busy', 'true');
    state.controls.forEach(([control]) => { control.disabled = true; });
    pending.set(form, state);
  }

  // Capture repeats before HTMX or another delegated submit listener can queue
  // another request. The first submit is left to validation and its own handler.
  document.addEventListener('submit', event => {
    if (!pending.has(event.target)) return;
    event.preventDefault();
    event.stopImmediatePropagation();
  }, true);

  window.addEventListener('submit', event => {
    const form = event.target, submitter = event.submitter;
    if (!form?.matches?.('form') || event.defaultPrevented || optedOut(form, submitter)) return;
    const method = submitter?.getAttribute('formmethod') ?? form.getAttribute('method') ?? 'get';
    const target = submitter?.getAttribute('formtarget') ?? form.getAttribute('target') ?? '';
    if (method.toLowerCase() !== 'post' || (target && target !== '_self') || submitter?.type === 'image') return;
    lock(form, submitter, true);
  });

  window.addEventListener('htmx:beforeRequest', event => {
    const {elt, requestConfig, xhr} = event.detail || {};
    const verb = requestConfig?.verb?.toLowerCase();
    // Background calculations and selection-change previews keep their existing
    // cancellation/replace behavior. Only submitted write forms acquire a lock.
    if (event.defaultPrevented || !requestConfig || !verb || verb === 'get'
      || requestConfig.triggeringEvent?.type !== 'submit') return;
    const form = elt?.closest?.('form');
    const submitter = requestConfig.triggeringEvent.submitter;
    if (!form || optedOut(form, submitter)) return;
    if (pending.has(form)) { event.preventDefault(); return; }
    lock(form, submitter, false);
    requests.set(xhr, form);
  });

  window.addEventListener('htmx:afterRequest', event => {
    const xhr = event.detail.xhr, form = requests.get(xhr);
    if (!form) return;
    reset(form);
    requests.delete(xhr);
  });
  window.addEventListener('pageshow', () => {
    [...pending.keys()].forEach(reset);
    requests.clear();
  });
})();
