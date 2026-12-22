/* IDs only, scoped to this user/workspace and the exact filtered result set. */
(() => {
  if (window.rokkadLoanSelectionReady) return;
  window.rokkadLoanSelectionReady = true;
  let scope = '', key = '', selected = new Set(), closing = new Set(), labels = new Set(), reminders = new Set();
  let filterSignature;
  const filters = () => {
    const form = document.getElementById('loan-search-form');
    return JSON.stringify(form ? [...new FormData(form)].filter(([name]) => name !== 'amounts') : []);
  };
  const root = () => document.getElementById('loan-results');
  const boxes = () => [...(root()?.querySelectorAll('[data-loan-select]') || [])];
  const limit = () => Number(root()?.dataset.selectionMax || 20);
  const remember = () => {
    // Only IDs are persisted, including ID subsets for advisory action hints.
    // Every command still rechecks current records and authority on the server.
    try { window.sessionStorage.setItem(key, JSON.stringify({scope, ids: [...selected], closeIds: [...closing], labelIds: [...labels], reminderIds: [...reminders]})); }
    catch (_) { /* In-memory selection still works when storage is unavailable. */ }
  };
  const available = action => {
    if (action !== 'settle' && selected.size > Number(root()?.dataset.groupMax || 20)) return false;
    const eligible = {settle: closing, close: closing, labels, reminders, second_reminder: reminders}[action];
    if (!eligible) return false;
    return !!selected.size && [...selected].every(id => eligible.has(id));
  };
  const refreshCapabilities = () => {
    root()?.querySelectorAll('[data-loan-capabilities]').forEach(row => {
      const id = row.dataset.loanCapabilities;
      if (!selected.has(id)) { closing.delete(id); labels.delete(id); reminders.delete(id); return; }
      if (row.dataset.close === '1') closing.add(id); else closing.delete(id);
      if (row.dataset.labels === '1') labels.add(id); else labels.delete(id);
      if (row.dataset.reminders === '1') reminders.add(id); else reminders.delete(id);
    });
    for (const ids of [closing, labels, reminders]) for (const id of ids) if (!selected.has(id)) ids.delete(id);
  };
  const paint = () => {
    const result = root();
    if (!result) return;
    const visible = boxes();
    visible.forEach(box => { box.checked = selected.has(box.value); });
    const count = document.getElementById('loan-selection-count');
    if (count) count.textContent = `${selected.size} loan${selected.size === 1 ? '' : 's'} selected`;
    result.querySelectorAll('[data-selected-action]').forEach(button => {
      button.disabled = !available(button.value) || result.getAttribute('aria-busy') === 'true';
    });
    const toolbar = document.getElementById('loan-selection-form');
    toolbar?.classList.toggle('has-selection', !!selected.size);
    const hint = document.getElementById('loan-selection-eligibility');
    if (hint) {
      const reasons = [];
      if (selected.size > Number(result.dataset.groupMax || 20)) reasons.push(available('settle') ? 'Use independent settlements for larger selections.' : 'Only select active loans with collateral.');
      else if (selected.size && result.querySelector('[data-selected-action][value="close"]') && !available('close')) reasons.push('Closing needs active loans with outstanding collateral.');
      if (selected.size && selected.size <= Number(result.dataset.groupMax || 20) && !available('labels')) reasons.push('Labels need an issued number and recorded collateral.');
      hint.textContent = reasons.join(' ') + (reasons.length && !available('settle') ? ' Remove ineligible loans or clear the selection.' : '');
    }
    const clear = result.querySelector('[data-selection-clear]');
    if (clear) clear.hidden = !selected.size;
    const page = result.querySelector('[data-selection-page]');
    if (page) {
      const checked = visible.filter(box => box.checked).length;
      page.checked = !!visible.length && checked === visible.length;
      page.indeterminate = checked > 0 && checked < visible.length;
      page.disabled = !visible.length;
    }
    const pageControl = result.querySelector('[data-selection-page-control]');
    if (pageControl) pageControl.hidden = !visible.length;
    const extra = result.querySelector('[data-selection-inputs]');
    if (extra) {
      extra.replaceChildren();
      const onPage = new Set(visible.map(box => box.value));
      for (const id of selected) {
        if (onPage.has(id)) continue;
        const input = document.createElement('input');
        input.type = 'hidden'; input.name = 'loans'; input.value = id;
        extra.append(input);
      }
    }
  };
  const notice = text => {
    const node = document.getElementById('loan-selection-notice');
    if (node) node.textContent = text;
  };
  const reset = () => { selected.clear(); closing.clear(); labels.clear(); reminders.clear(); remember(); paint(); };
  const initialise = () => {
    const result = root();
    if (!result) return;
    if (filterSignature === undefined) filterSignature = filters();
    const nextScope = result.dataset.selectionScope, nextKey = result.dataset.selectionKey;
    if (nextScope !== scope || nextKey !== key) {
      scope = nextScope; key = nextKey; selected = new Set(); closing = new Set(); labels = new Set(); reminders = new Set();
      try {
        const saved = JSON.parse(window.sessionStorage.getItem(key) || 'null');
        if (saved?.scope === scope && Array.isArray(saved.ids)) {
          selected = new Set(saved.ids.filter(id => typeof id === 'string' && /^[1-9]\d*$/.test(id)).slice(0, limit()));
          closing = new Set((Array.isArray(saved.closeIds) ? saved.closeIds : []).filter(id => selected.has(id)));
          labels = new Set((Array.isArray(saved.labelIds) ? saved.labelIds : []).filter(id => selected.has(id)));
          reminders = new Set((Array.isArray(saved.reminderIds) ? saved.reminderIds : []).filter(id => selected.has(id)));
        }
      } catch (_) { /* Missing, corrupt or unavailable storage starts empty. */ }
    }
    refreshCapabilities(); remember();
    result.dataset.selectionReady = '1';
    paint();
  };
  document.addEventListener('change', event => {
    const box = event.target;
    if (box.matches('[data-loan-select]')) {
      if (!box.checked) selected.delete(box.value);
      else if (selected.size < limit()) selected.add(box.value);
      else notice(`Choose up to ${limit()} loans. Clear or remove a selection first.`);
      refreshCapabilities(); remember(); paint();
    } else if (box.matches('[data-selection-page]')) {
      const visible = boxes();
      if (!box.checked) visible.forEach(item => selected.delete(item.value));
      else {
        visible.forEach(item => { if (selected.size < limit()) selected.add(item.value); });
        if (visible.some(item => !selected.has(item.value))) notice(`Selection is limited to ${limit()} loans; some loans on this page are not selected.`);
      }
      refreshCapabilities(); remember(); paint();
    }
  });
  const filterChanged = event => {
    if (event.target.closest('#loan-search-form') && !['amounts', ''].includes(event.target.name || '')) {
      const changed = filters();
      if (changed === filterSignature) return;
      filterSignature = changed;
      reset(); notice('Selection cleared because the filters changed.');
    }
  };
  document.addEventListener('input', filterChanged);
  document.addEventListener('change', filterChanged);
  // Select2 changes are jQuery events, not ordinary browser change events.
  if (window.jQuery) window.jQuery(document).on('change', '#id_borrower', event => filterChanged(event));
  document.addEventListener('click', event => {
    if (event.target.closest('[data-selection-clear]')) { reset(); notice('Selection cleared.'); }
  });
  document.addEventListener('submit', event => {
    if (event.target.id !== 'loan-selection-form') return;
    if (!available(event.submitter?.value) || root()?.getAttribute('aria-busy') === 'true') {
      event.preventDefault(); notice('Select loans after the search finishes.');
    } else paint();
  });
  document.addEventListener('htmx:beforeRequest', event => {
    if (event.detail.target?.id === 'loan-results') {
      root()?.querySelectorAll('[data-selected-action]').forEach(button => { button.disabled = true; });
    }
  });
  document.addEventListener('htmx:afterSwap', event => {
    if (event.detail.target?.id === 'loan-results') initialise();
  });
  document.addEventListener('htmx:afterRequest', event => {
    if (event.detail.target?.id === 'loan-results') paint();
  });
  window.addEventListener('pageshow', initialise);
  initialise();
})();
