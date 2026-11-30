(() => {
  const full = document.getElementById('reminder-full');
  const stationery = document.getElementById('reminder-stationery');
  const message = document.getElementById('reminder-layout-message');
  const fields = [...document.querySelectorAll('.stationery-field')];

  document.fonts.ready.then(() => {
    full.checked = true;
    stationery.disabled = false;
  });
  full.addEventListener('change', () => {
    delete document.body.dataset.layout;
    message.textContent = '';
  });
  stationery.addEventListener('change', () => {
    document.body.dataset.layout = 'stationery';
    const overflow = fields.find(field =>
      field.scrollHeight > field.clientHeight || field.scrollWidth > field.clientWidth
    );
    if (overflow) {
      const loan = overflow.closest('.stationery-page').getAttribute('aria-label');
      delete document.body.dataset.layout;
      full.checked = true;
      message.textContent = `Loan ${loan} does not fit on the preprinted sheet. Use the full template for this selection.`;
    }
  });
})();
