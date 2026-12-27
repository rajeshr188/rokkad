/* Live loan amounts and the review token for current-state payout. */
function initPawnDraftAmounts() {
  const form = document.querySelector('form[data-live-amounts]');
  if (!form || form.dataset.amountsInitialized) return;
  form.dataset.amountsInitialized = 'true';
  const content = form.querySelector('[data-amounts-content]');
  const button = form.querySelector('[data-recalculate]');
  const rows = form.querySelector('#collateral-formset');
  const strip = form.closest('.loan-counter')?.querySelector('[data-payout-strip]');
  function showPayout(result) {
    if (!strip) return;
    // Mirror only the server's current, signed estimate. Never sum browser fields.
    const amount = result?.dataset.state === 'calculated' && result.querySelector('[name=payout_review]')
      ? result.querySelector('[data-net-payout]')?.textContent.trim() : null;
    const labels = {calculating: 'Updating', attention: 'Check'};
    strip.querySelector('[data-payout-amount]').textContent = amount || labels[result?.dataset.state] || '\u2014';
    strip.hidden = false;
  }
  const isCurrent = form.dataset.payoutReview === 'true';
  const fields = ['metal', 'gross_weight', 'net_weight', 'purity_percentage',
    'latest_appraised_value', 'allocated_principal', 'quantity',
    'interest_rate_override', 'interest_override_reason', 'collateral_item_id'];
  let revision = 0, timer, controller, previous;
  const value = name => form.elements.namedItem(name)?.value || '';
  function snapshot() {
    const data = new URLSearchParams({
      series: value('series'), loan_date: value('loan_date'), draft: form.dataset.draftId || '',
      ltv_override_ratio: value('ltv_override_ratio'), ltv_override_reason: value('ltv_override_reason'),
      'collateral-TOTAL_FORMS': value('collateral-TOTAL_FORMS'),
      'collateral-INITIAL_FORMS': value('collateral-INITIAL_FORMS') || '0',
    });
    if (form.elements.namedItem('confirm_ltv_exception')?.checked) data.set('confirm_ltv_exception', 'on');
    if (isCurrent) data.set('submission_token', value('submission_token'));
    let complete = !!data.get('series') && !!data.get('loan_date'), active = 0;
    rows.querySelectorAll('[data-collateral-form]').forEach(row => {
      const field = key => row.querySelector(`[name$="-${key}"]`);
      const metal = field('metal');
      if (!metal) return;
      const prefix = metal.name.slice(0, -'metal'.length);
      const deleted = !!field('DELETE')?.checked;
      if (deleted) { data.set(prefix + 'DELETE', 'on'); return; }
      active++;
      // Customer/contact details, descriptions and photos stay on the form.
      data.set(prefix + 'description', `Item ${active}`);
      fields.forEach(key => data.set(prefix + key, field(key)?.value || ''));
      if (['metal', 'gross_weight', 'net_weight', 'purity_percentage', 'allocated_principal']
        .some(key => !field(key)?.value.trim())) complete = false;
      if (row.querySelector('[data-direct-appraisal]')?.dataset.policyRequired === 'true'
        && !field('latest_appraised_value')?.value.trim()) complete = false;
    });
    return {data, complete: complete && active > 0};
  }

  function status(state, message) {
    const result = document.createElement('p');
    result.dataset.state = state;
    result.className = state === 'attention' ? 'text-danger mb-0' : 'text-body-secondary mb-0';
    result.textContent = message;
    content.replaceChildren(result); // Never leave an outdated amount visible.
    showPayout(result);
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
      if (current()) {
        content.replaceChildren(result);
        showPayout(result);
        content.setAttribute('aria-busy', 'false');
      }
    } catch (error) {
      if (current()) status('attention', 'Needs attention · calculation unavailable. Check your connection and select Recalculate. Your entries and photos are retained.');
    } finally { clearTimeout(timeout); }
  }

  function refresh(force = false) {
    const {data, complete} = snapshot();
    const signature = data.toString();
    if (!force && signature === previous) return;
    previous = signature;
    const key = ++revision;
    clearTimeout(timer);
    controller?.abort();
    if (!complete) {
      status('incomplete', 'Incomplete · enter the series, loan date, weights, purity, principal and any required appraisal.');
      return;
    }
    status('calculating', 'Calculating…');
    if (force) calculate(data, key);
    else timer = setTimeout(() => {
      // The latest preflight refreshes the preview with the resulting policy.
      if (form.dataset.rateCheckPending === 'true') {
        status('calculating', 'Waiting for prices. Select Recalculate to retry.');
        return;
      }
      calculate(data, key);
    }, 450);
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
  if (isCurrent && value('payout_review')) {
    previous = snapshot().data.toString();
    showPayout(content.querySelector('[data-amounts-result]'));
  } else refresh();
}
document.addEventListener('DOMContentLoaded', initPawnDraftAmounts);
document.addEventListener('loan-entry:ready', initPawnDraftAmounts);
