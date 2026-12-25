/* Ordinary GET forms and links work without this enhancement. */
(() => {
  if (window.rokkadLoanDirectoryReady) return;
  window.rokkadLoanDirectoryReady = true;
  // Save only an opaque row ID, never borrower names, phones or search text.
  const rowKey = 'rokkad.loanFocus:' + location.pathname;
  document.addEventListener('click', event => {
    const link = event.target.closest('a[href]');
    const row = link?.closest('[data-loan-capabilities]');
    if (!row || !link.search.includes('return_to=') || event.ctrlKey || event.metaKey) return;
    try { sessionStorage.setItem(rowKey, row.dataset.loanCapabilities); } catch {}
  });
  window.addEventListener('pageshow', () => {
    try {
      const id = sessionStorage.getItem(rowKey);
      sessionStorage.removeItem(rowKey);
      if (!id || !/^[0-9]+$/.test(id)) return;
      const row = document.querySelector(`[data-loan-capabilities="${id}"]`);
      row?.querySelector('.directory-name')?.focus({preventScroll: true});
      row?.scrollIntoView({block: 'nearest'});
    } catch {}
  });
  // Select2 emits jQuery change events; submit through the existing GET/HTMX form.
  if (window.jQuery) window.jQuery(document).on('change', '#id_borrower', function () {
    const form = document.getElementById('loan-search-form');
    if (!form) return;
    const legacySearch = form.querySelector('[name="borrower_q"]');
    if (legacySearch) legacySearch.value = '';
    form.requestSubmit();
  });
  document.addEventListener('click', event => {
    const link = event.target.closest('[data-filter-error]');
    if (!link) return;
    const field = document.getElementById(link.hash.slice(1));
    if (!field) return;
    event.preventDefault();
    let disclosure = field?.closest('details');
    while (disclosure) { disclosure.open = true; disclosure = disclosure.parentElement?.closest('details'); }
    field?.focus();
  });
})();
