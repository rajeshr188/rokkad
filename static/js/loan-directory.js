/* Ordinary GET forms and links work without this enhancement. */
(() => {
  if (window.rokkadLoanDirectoryReady) return;
  window.rokkadLoanDirectoryReady = true;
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
