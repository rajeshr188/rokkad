(() => {
  document.querySelectorAll('[data-vault-form] .list-order select').forEach(select => {
    select.addEventListener('change', () => select.form.requestSubmit());
  });

  const outcome = document.querySelector('[data-resolution] select[name=outcome]');
  if (outcome) {
    const showSettlement = () => {
      const lost = outcome.value === 'LOST_COMPENSATED';
      document.querySelectorAll('[data-compensation]').forEach(group => {
        group.hidden = !lost;
        group.querySelectorAll('input').forEach(input => {
          input.disabled = !lost;
          input.required = lost;
        });
      });
    };
    outcome.addEventListener('change', showSettlement);
    showSettlement();
  }

  document.addEventListener('change', event => {
    if (!event.target.matches('.vault-actions select[name=result]')) return;
    const location = event.target.form.elements.actual_location;
    location.required = event.target.value === 'MISPLACED';
    location.disabled = !location.required;
    location.closest('label').hidden = location.disabled;
  });

  const dialog = document.getElementById('count-confirm');
  if (!dialog) return;
  let confirmed = false;
  document.addEventListener('submit', event => {
    const form = event.target;
    if (confirmed || !form.matches('[data-confirm-packet], [data-sign-count], [data-resolution]')) return;
    event.preventDefault();
    const button = event.submitter;
    const signing = form.hasAttribute('data-sign-count');
    const resolving = form.hasAttribute('data-resolution');
    const title = signing ? 'Sign this count?' : resolving ? 'Save this resolution?' : 'Confirm packet';
    let message;
    if (signing) {
      message = form.dataset.signCount;
    } else if (resolving) {
      message = form.elements.outcome.selectedOptions[0].text + '. The original observation stays on record.';
    } else {
      const packet = form.dataset.confirmPacket === 'Exact scan'
        ? (button?.name === 'choose' ? button.textContent : form.elements.scan.value)
        : form.dataset.confirmPacket;
      const result = form.querySelector('select[name=result]')?.selectedOptions[0].text || 'Found';
      const location = form.elements.actual_location;
      const place = location && !location.disabled && location.value ? ' · ' + location.selectedOptions[0].text : '';
      message = packet + ' · ' + result + place + '. This records the sealed packet only. The result is final.';
    }
    dialog.querySelector('h2').textContent = title;
    dialog.querySelector('p').textContent = message;
    dialog.querySelector('[value=save]').textContent = signing ? 'Sign and close' : 'Confirm and save';
    dialog.returnValue = '';
    dialog.addEventListener('close', () => {
      if (dialog.returnValue !== 'save' || !form.isConnected) return;
      confirmed = true;
      try { form.requestSubmit(button || undefined); } finally { confirmed = false; }
    }, {once: true});
    dialog.showModal();
  });
})();
