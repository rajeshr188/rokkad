(() => {
  const find = selector => document.querySelector(selector);
  const panel = find('#settlements');
  const rows = [...panel.querySelectorAll('tbody tr[data-token]')].filter(row => row.dataset.token);
  const confirm = find('#confirm-rows');
  const save = find('#submit-rows');
  const progress = find('#progress');
  const all = find('#select-page');
  const mark = find('#mark-return');
  const selected = () => rows.filter(row => row.querySelector('.include').checked);
  const cents = value => {
    if (!/^\d{1,16}(\.\d{1,2})?$/.test(value)) return null;
    const [whole, fraction = ''] = value.split('.');
    return BigInt(whole + fraction.padEnd(2, '0'));
  };
  const money = n => (n < 0n ? '-' : '') + (n < 0n ? -n : n).toString().padStart(3, '0').replace(/(\d\d)$/, '.$1');
  let datesChanged = false;
  function update() {
    let total = 0n, concessions = 0n, corrections = 0n, returned = 0, valid = true;
    const active = selected();
    for (const row of rows) {
      const actual = cents(row.querySelector('.actual').value);
      const adjustment = row.querySelector('.adjust');
      const delta = actual === null ? 0n : actual - cents(row.dataset.interest);
      adjustment.hidden = !delta;
      adjustment.querySelector('span').textContent = money(delta);
      const amount = actual === null ? null : actual + cents(row.dataset.fixed);
      row.querySelector('.total').textContent = amount === null ? 'Check amount' : money(amount);
      if (!active.includes(row)) continue;
      const handingOver = row.querySelector('.returned').checked;
      if (handingOver) returned++;
      const decision = adjustment.querySelector('select').value;
      if (amount === null || (delta && !decision) || (!amount && !handingOver)) valid = false;
      if (decision === 'concession') {
        if (delta >= 0n) valid = false;
        else concessions -= delta;
      }
      if (decision === 'correction') corrections += delta;
      total += amount || 0n;
    }
    all.checked = active.length > 0 && active.length === rows.filter(row => !row.dataset.done).length;
    all.indeterminate = !!active.length && !all.checked;
    mark.disabled = !active.length;
    save.disabled = datesChanged || !valid || !active.length || !confirm.checked;
    find('#totals').textContent = active.length + ' selected / ' + returned + ' returns / INR ' +
      money(total) + ' collected / concessions ' + money(concessions) + ' / corrections ' + money(corrections) +
      (valid ? '' : ' - Check amounts, differences and zero-balance returns.');
  }
  panel.addEventListener('keydown', event => {
    if (event.key !== 'Enter' || !event.target.matches('.actual')) return;
    event.preventDefault();
    const fields = [...panel.querySelectorAll('.actual:enabled:not([readonly])')];
    const next = fields[fields.indexOf(event.target) + (event.shiftKey ? -1 : 1)];
    if (next) { next.focus(); next.select(); }
  });
  panel.addEventListener('input', event => {
    const target = event.target;
    if (target !== confirm) confirm.checked = false;
    if (target === all) {
      for (const row of rows) if (!row.dataset.done) row.querySelector('.include').checked = all.checked;
    }
    if (target.matches('.actual')) target.closest('tr').querySelector('.adjust select').value = '';
    update();
  });
  document.querySelectorAll('input[form="dates"], #dates input').forEach(input => {
    input.addEventListener('input', () => {
      datesChanged = true;
      confirm.checked = false;
      progress.textContent = 'Recalculate dates before entering amounts or confirming.';
      update();
    });
  });
  mark.addEventListener('click', () => {
    for (const row of selected()) row.querySelector('.returned').checked = true;
    confirm.checked = false;
    update();
  });
  save.addEventListener('click', async () => {
    if (save.disabled) return;
    update();
    if (save.disabled) return;
    const pending = selected();
    const controls = [...document.querySelectorAll('#settlements select:enabled, #settlements input:enabled, #settlements button:enabled, #dates input:enabled, #dates button:enabled, form[method="post"] button:enabled')];
    controls.forEach(control => { control.disabled = true; });
    let saved = 0;
    let uncertain = false;
    for (const row of pending) {
      const outcome = row.querySelector('.outcome');
      const body = new FormData();
      body.set('csrfmiddlewaretoken', find('[name=csrfmiddlewaretoken]').value);
      body.set('loan_id', row.dataset.id);
      body.set('token', row.dataset.token);
      body.set('day', row.dataset.date);
      body.set('actual', row.querySelector('.actual').value);
      body.set('confirmed', 'on');
      body.set('difference', row.querySelector('.adjust select').value);
      if (row.querySelector('.returned').checked) body.set('returned', 'on');
      outcome.textContent = 'Saving...';
      try {
        const response = await fetch(location.pathname, {method: 'POST', body, redirect: 'error'});
        const result = await response.json();
        if (!response.ok && result.error) {
          outcome.textContent = result.error;
          continue;
        }
        if (!response.ok || !result.result) throw Error();
        outcome.textContent = result.result;
        row.dataset.done = '1';
        row.querySelector('.include').checked = false;
        saved++;
      } catch {
        outcome.textContent = 'Result uncertain. Refresh saved progress before continuing.';
        uncertain = true;
        break;
      }
    }
    controls.forEach(control => { control.disabled = !!control.closest('[data-done]'); });
    confirm.checked = false;
    progress.textContent = saved + ' of ' + pending.length + ' saved in this submission. ' +
      (uncertain ? 'Stopped. Refresh before retrying.' : 'Check any remaining rows.');
    datesChanged ||= uncertain;
    update();
  });
  update();
})();
