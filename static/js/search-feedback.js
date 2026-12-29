/* Shared feedback for authenticated HTMX directory results. */
(() => {
  const focusAfterSwap = new WeakMap();
  const feedback = event => event.detail.target?.dataset?.searchFeedback;
  const element = id => document.getElementById(id);
  const finish = target => element(target.id)?.removeAttribute('aria-busy');

  document.addEventListener('htmx:beforeRequest', event => {
    const prefix = feedback(event);
    if (!prefix) return;
    const {target, elt, triggeringEvent} = event.detail;
    element(prefix + '-search-error').hidden = true;
    focusAfterSwap.set(target, elt?.hasAttribute('data-results-page') ||
      (target.hasAttribute('data-focus-on-submit') && triggeringEvent?.type === 'submit'));
    target.setAttribute('aria-busy', 'true');
  });
  document.addEventListener('htmx:beforeSwap', event => {
    if (!feedback(event)) return;
    const {target, xhr} = event.detail;
    if (xhr.status >= 200 && xhr.status < 300 && xhr.getResponseHeader('X-Rokkad-Fragment') !== target.id) {
      event.detail.shouldSwap = false;
      const destination = new URL(xhr.responseURL, window.location.href);
      if (destination.origin === window.location.origin) window.location.assign(destination.href);
    }
  });
  document.addEventListener('htmx:afterSwap', event => {
    const prefix = feedback(event);
    if (!prefix) return;
    const {target} = event.detail;
    finish(target);
    const heading = element(target.id + '-title');
    element(prefix + '-search-announcement').textContent = heading?.textContent || '';
    const languageNext = element('navbar-language')?.closest('form')?.querySelector('[name=next]');
    if (languageNext) languageNext.value = window.location.pathname + window.location.search;
    if (focusAfterSwap.get(target)) heading?.focus();
  });
  document.addEventListener('htmx:afterRequest', event => {
    const prefix = feedback(event);
    if (!prefix) return;
    finish(event.detail.target);
    if (event.detail.failed) element(prefix + '-search-error').hidden = false;
  });

  // Mirror the native sort choice below the compact toolbar.
  function showOrder(select) {
    const caption = select.closest('.loan-directory, .party-directory')?.querySelector('.list-caption');
    if (caption) caption.textContent = select.selectedOptions[0]?.textContent.trim() || '';
  }
  document.querySelectorAll('.list-order select').forEach(showOrder);
  document.addEventListener('change', event => {
    if (event.target.matches('.list-order select')) showOrder(event.target);
  });
})();
