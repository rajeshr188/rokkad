/* Advisory server quote only; Save/Review keep their own authoritative checks. */
function initPawnDraftAmounts() {
  const form = document.querySelector('form[data-live-amounts]');
  if (!form || form.dataset.amountsInitialized) return;
  form.dataset.amountsInitialized = 'true';
  const content = form.querySelector('[data-amounts-content]');
  const button = form.querySelector('[data-recalculate]');
  const rows = form.querySelector('#collateral-formset');
  const fields = ['metal', 'gross_weight', 'net_weight', 'purity_percentage',
    'latest_appraised_value', 'allocated_principal', 'quantity',
    'interest_rate_override', 'interest_override_reason', 'collateral_item_id'];
  const required = [
    ['metal', 'metal'], ['gross_weight', 'gross weight'], ['net_weight', 'net weight'],
    ['purity_percentage', 'purity'], ['allocated_principal', 'principal'],
  ];
  let revision = 0, timer, controller, previous;
  const value = name => form.elements.namedItem(name)?.value || '';

  function snapshot() {
    const data = new URLSearchParams({
      series: value('series'), loan_date: value('loan_date'), draft: form.dataset.draftId || '',
      ltv_override_ratio: value('ltv_override_ratio'), ltv_override_reason: value('ltv_override_reason'),
      'collateral-TOTAL_FORMS': value('collateral-TOTAL_FORMS'),
      'collateral-INITIAL_FORMS': value('collateral-INITIAL_FORMS') || '0',
    });
    let missing = !data.get('series') ? 'Choose a register to calculate loan amounts.'
      : !data.get('loan_date') ? 'Enter the loan date to calculate loan amounts.' : '';
    let active = 0;
    rows.querySelectorAll('[data-collateral-form]').forEach(row => {
      const field = key => row.querySelector(`[name$="-${key}"]`);
      const metal = field('metal');
      if (!metal) return;
      const prefix = metal.name.slice(0, -'metal'.length);
      const deleted = !!field('DELETE')?.checked;
      if (deleted) { data.set(prefix + 'DELETE', 'on'); return; }
      active++;
      // Descriptions, customer/contact details, photos and submission tokens
      // are irrelevant to economics and are never uploaded by this request.
      data.set(prefix + 'description', `Item ${active}`);
      fields.forEach(key => data.set(prefix + key, field(key)?.value || ''));
      const missingFields = required.filter(([key]) => !field(key)?.value.trim())
        .map(([, label]) => label);
      if (row.querySelector('[data-direct-appraisal]')?.dataset.policyRequired === 'true'
        && !field('latest_appraised_value')?.value.trim()) missingFields.push('appraisal');
      if (!missing && missingFields.length) {
        missing = `Enter ${missingFields.join(', ')} for collateral item ${active}.`;
      }
    });
    return {data, missing: missing || (active === 0 ? 'Add a collateral item to calculate loan amounts.' : '')};
  }

  function status(state, message) {
    const result = document.createElement('p');
    result.dataset.state = state;
    result.className = state === 'attention' ? 'text-danger mb-0' : 'text-body-secondary mb-0';
    result.textContent = message;
    content.replaceChildren(result); // Never leave an outdated amount visible.
    content.setAttribute('aria-busy', String(state === 'calculating'));
  }

  async function calculate(data, key) {
    const current = () => key === revision && form.isConnected
      && data.toString() === snapshot().data.toString();
    const requestController = new AbortController();
    controller = requestController;
    const signal = requestController.signal;
    const timeout = setTimeout(() => requestController.abort(), 15000);
    try {
      const body = new URLSearchParams(data);
      body.set('request_key', String(key));
      body.set('csrfmiddlewaretoken', value('csrfmiddlewaretoken'));
      const response = await fetch(form.dataset.liveAmounts, {
        method: 'POST', body, credentials: 'same-origin', signal,
        headers: {'Accept': 'text/html'},
      });
      if (!response.ok) throw new Error('Calculation unavailable');
      const doc = new DOMParser().parseFromString(await response.text(), 'text/html');
      const result = doc.querySelector('[data-amounts-result]');
      if (!result || result.dataset.requestKey !== String(key)
        || !['calculated', 'incomplete', 'attention'].includes(result.dataset.state)) {
        throw new Error('Calculation unavailable');
      }
      if (current()) { content.replaceChildren(result); content.setAttribute('aria-busy', 'false'); }
    } catch (error) {
      if (current()) status('attention', 'Needs attention · calculation unavailable. Check your connection and select Recalculate. Your entries and photos are retained.');
    } finally { clearTimeout(timeout); }
  }

  function refresh(force = false) {
    const {data, missing} = snapshot();
    const signature = data.toString();
    if (!force && signature === previous) return;
    previous = signature;
    const key = ++revision;
    clearTimeout(timer);
    controller?.abort();
    if (missing) {
      status('incomplete', missing);
      return;
    }
    status('calculating', 'Calculating…');
    if (force) calculate(data, key);
    else timer = setTimeout(() => calculate(data, key), 450);
  }
  button.addEventListener('click', event => { event.preventDefault(); refresh(true); });
  // Keep the ordinary preview POST as a no-JavaScript fallback only.
  button.type = 'button';
  button.hidden = false;
  ['input', 'change', 'loan-collateral:changed'].forEach(name =>
    form.addEventListener(name, () => refresh()));
  form.addEventListener('loan-valuation:checked', () => { previous = null; refresh(); });
  new MutationObserver(() => refresh()).observe(rows, {childList: true});
  if (window.jQuery) window.jQuery(form).on('change', 'select', () => refresh());
  refresh();
}
document.addEventListener('DOMContentLoaded', initPawnDraftAmounts);
document.addEventListener('loan-entry:ready', initPawnDraftAmounts);
