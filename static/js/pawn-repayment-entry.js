/* Disclose source facts without disabling fields or changing recorded values. */
(() => {
  document.querySelectorAll('[data-paper-receipt-details]').forEach(details => {
    const mode = details.closest('form')?.querySelector('[name=recording_purpose]');
    if (!mode || details.dataset.repaymentReady) return;
    details.dataset.repaymentReady = 'true';
    const update = () => {
      details.open = mode.value === 'PAPER' || !!details.querySelector('[aria-invalid="true"]');
    };
    mode.addEventListener('change', update);
    update();
  });
})();
