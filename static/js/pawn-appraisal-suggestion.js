/* HTMX retrieves suggestions; the server owns valuation arithmetic. */
function initPawnAppraisalSuggestion() {
  const container = document.getElementById('collateral-formset');
  const date = document.getElementById('id_loan_date');
  const series = document.getElementById('id_series');
  if (!container || !date || !window.htmx || container.dataset.appraisalInitialized) return;
  container.dataset.appraisalInitialized = 'true';
  const form = container.closest('form');
  if (form?.hasAttribute('data-recorded-terms')) return;
  const currentState = !!container.closest('[data-new-loan-entry]')?.querySelector('[data-current-state-entry]');
  const confirmation = form?.querySelector('[data-confirm-ltv]');
  const checkbox = confirmation?.querySelector('input[type="checkbox"]');
  const states = new WeakMap();
  function refreshConfirmation(reset = false) {
    if (!checkbox) return;
    const openRows = [...container.querySelectorAll('[data-collateral-form]')]
      .filter(row => !row.hidden && !field(row, 'DELETE')?.checked);
    const aboveLimit = openRows.some(row => states.get(row)?.panel.querySelector('[data-above-ltv-limit]'));
    const aboveValue = openRows.some(row => states.get(row)?.panel.querySelector('[data-above-collateral-value]'));
    const canConfirm = aboveLimit && !aboveValue;
    confirmation.hidden = !canConfirm;
    if ((reset || !canConfirm) && checkbox.checked) {
      checkbox.checked = false;
      checkbox.dispatchEvent(new Event('change', {bubbles: true}));
    }
  }
  const field = (row, name) => row.querySelector(`[name$="-${name}"]`);
  function initialise(row) {
    if (states.has(row)) return states.get(row);
    const input = field(row, 'latest_appraised_value');
    const panel = document.createElement('div');
    panel.className = 'form-text';
    panel.setAttribute('role', 'status');
    panel.setAttribute('aria-live', 'polite');
    panel.setAttribute('hx-params', 'metal,gross_weight,net_weight,purity,as_of,request_key,series,appraisal,principal,current_state_entry');
    const guidance = row.querySelector('[data-direct-valuation-guidance]');
    if (guidance) guidance.append(panel);
    else input.insertAdjacentElement('afterend', panel);
    const state = {input, panel, manual: input.value !== '', key: 0, timer: null};
    states.set(row, state);
    panel.addEventListener('htmx:beforeSwap', event => {
      const response = new DOMParser().parseFromString(event.detail.xhr.responseText, 'text/html');
      const result = response.querySelector('[data-appraisal-result]');
      if (!result || result.dataset.requestKey !== String(state.key) || row.hidden) event.detail.shouldSwap = false;
    });
    panel.addEventListener('htmx:afterSwap', () => {
      const result = panel.querySelector('[data-appraisal-result]');
      if (result?.dataset.requestKey !== String(state.key) || row.hidden) return;
      const valuation = result.dataset.eligibleValue;
      const changed = state.valuation !== undefined && state.valuation !== valuation;
      state.valuation = valuation;
      refreshConfirmation(changed);
      if (state.input.value !== result.dataset.value && !state.manual && result.dataset.value) fill(state, result.dataset.value);
    });
    panel.addEventListener('click', event => {
      if (!event.target.closest('[data-apply-appraisal]')) return;
      const value = panel.querySelector('[data-appraisal-result]')?.dataset.value;
      if (value) { state.manual = false; fill(state, value); request(row, true); }
    });
    return state;
  }
  function fill(state, value) {
    state.input.value = value;
    state.input.toggleAttribute('data-suggested-appraisal', currentState && Boolean(value));
    state.input.dispatchEvent(new CustomEvent('input', {bubbles: true, detail: {appraisalSuggestion: true}}));
  }
  function request(row, preserveAppraisal = false) {
    const state = initialise(row);
    clearTimeout(state.timer);
    state.key += 1;
    htmx.trigger(state.panel, 'htmx:abort');
    const manualAppraisal = form?.dataset.valuationMethod === 'LATEST_APPRAISAL';
    state.panel.hidden = (!currentState && manualAppraisal)
      || !!form?.elements.namedItem('ltv_override_ratio')?.value;
    if (state.panel.hidden) { state.panel.replaceChildren(); return; }
    if ((!manualAppraisal || currentState) && !state.manual && !preserveAppraisal) fill(state, '');
    const values = {
      metal: field(row, 'metal').value, gross_weight: field(row, 'gross_weight').value,
      net_weight: field(row, 'net_weight').value, purity: field(row, 'purity_percentage').value,
      as_of: date.value, request_key: state.key,
      series: series?.value || '', appraisal: state.input.value,
      principal: field(row, 'allocated_principal').value,
      current_state_entry: currentState ? '1' : '',
    };
    if (row.hidden || field(row, 'DELETE')?.checked) { state.panel.replaceChildren(); return; }
    if (!values.as_of || !values.gross_weight || !values.net_weight || !values.purity) {
      state.panel.textContent = 'Enter gross weight, net weight, purity, and loan date for a suggested appraisal.';
      return;
    }
    state.panel.textContent = 'Checking buying rate…';
    refreshConfirmation();
    state.timer = setTimeout(() => {
      htmx.ajax('GET', container.dataset.appraisalUrl, {source: state.panel, target: state.panel, swap: 'innerHTML', values}).catch(() => {
        if (values.request_key === state.key) state.panel.textContent = 'Suggestion unavailable. Enter an appraisal manually or try again.';
      });
    }, 350);
  }
  container.addEventListener('input', event => {
    const row = event.target.closest('[data-collateral-form]');
    if (!row) return;
    const state = initialise(row);
    if (event.target === state.input) {
      if (!event.detail?.appraisalSuggestion) {
        state.input.removeAttribute('data-suggested-appraisal');
        state.manual = state.input.value !== '';
        request(row, true);
      }
      return;
    }
    if (event.target.name.endsWith('-allocated_principal')) { request(row, true); return; }
    if (/-(metal|gross_weight|net_weight|purity_percentage)$/.test(event.target.name)) request(row);
  });
  form?.addEventListener('input', event => {
    if (event.target === date || /-(metal|gross_weight|net_weight|purity_percentage|latest_appraised_value|allocated_principal)$/.test(event.target.name)) {
      refreshConfirmation(true);
    }
  });
  form?.addEventListener('loan-collateral:changed', () => refreshConfirmation(true));
  date.addEventListener('change', () => container.querySelectorAll('[data-collateral-form]').forEach(row => request(row)));
  const refreshSeries = () => container.querySelectorAll('[data-collateral-form]').forEach(row => request(row, true));
  form?.addEventListener('loan-valuation:checked', refreshSeries);
  form?.addEventListener('input', event => {
    if (event.target.name === 'ltv_override_ratio') refreshSeries();
  });
  const changeSeries = () => { refreshConfirmation(true); refreshSeries(); };
  if (series && window.jQuery) window.jQuery(series).on('change', changeSeries);
  else series?.addEventListener('change', changeSeries);
  new MutationObserver(records => records.forEach(record => record.addedNodes.forEach(node => {
    if (node.nodeType === 1 && node.matches('[data-collateral-form]')) {
      initialise(node);
      refreshConfirmation(true);
    }
  }))).observe(container, {childList: true});
  container.querySelectorAll('[data-collateral-form]').forEach(row => {
    request(row, true);
  });
  refreshConfirmation();
}
document.addEventListener("DOMContentLoaded", initPawnAppraisalSuggestion);
document.addEventListener("loan-entry:ready", initPawnAppraisalSuggestion);
