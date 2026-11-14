/* Reveal invalid fields before the browser moves focus to them. */
(() => {
  const form = document.querySelector('[data-collateral-correction]');
  if (!form) return;
  form.addEventListener('invalid', event => {
    let disclosure = event.target.closest('details');
    while (disclosure) {
      disclosure.open = true;
      disclosure = disclosure.parentElement.closest('details');
    }
  }, true);
})();
