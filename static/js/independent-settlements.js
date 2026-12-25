(() => {
  const find = selector => document.querySelector(selector);
  const loans = find('#settlement-loans');
  if (loans && window.jQuery?.fn.select2) {
    find('#settlement-picker').hidden = false;
    const picker = window.jQuery(loans).select2({
      width: '100%', maximumSelectionLength: Number(loans.dataset.max),
      placeholder: 'Ticket number or borrower',
      ajax: {url: loans.dataset.searchUrl, dataType: 'json', delay: 250,
        data: params => ({purpose: 'independent', q: params.term || '', page: params.page || 1})}
    });
    picker.data('select2').$container.find('.select2-search__field').attr({
      'aria-label': 'Search and select active loans', 'aria-describedby': 'settlement-search-help'
    });
  }
  const panel = find('#settlements');
  if (!panel) return;
  const rows = [...panel.querySelectorAll('tbody tr[data-token]')].filter(row => row.dataset.token);
  const confirm = find('#confirm-rows');
  const save = find('#submit-rows');
  const progress = find('#progress');
  const all = find('#select-page');
  const mark = find('#mark-return');
  const selectable = () => rows.filter(row => !row.dataset.done && !row.dataset.paymentOnly);
  const selected = () => rows.filter(row => row.querySelector('.include').checked);
  const cents = value => {
    if (!/^\d{1,16}(\.\d{1,2})?$/.test(value)) return null;
    const [whole, fraction = ''] = value.split('.');
    return BigInt(whole + fraction.padEnd(2, '0'));
  };
  const money = n => (n < 0n ? '-' : '') + (n < 0n ? -n : n).toString().padStart(3, '0').replace(/(\d\d)$/, '.$1');
  const single = find('#single-payment');
  let datesChanged = false;
  let collection = 0n;
  function update() {
    let total = 0n, concessions = 0n, corrections = 0n, returned = 0, valid = true;
    let principal = 0n, interest = 0n, fees = 0n;
    const active = selected();
    find('#totals').hidden = !active.length && completed > 0;
    for (const row of rows) {
      const actual = cents(row.querySelector('.actual').value);
      const adjustment = row.querySelector('.adjust');
      const delta = actual === null ? 0n : actual - cents(row.dataset.interest);
      adjustment.hidden = !delta;
      adjustment.querySelector('span').textContent = money(delta);
      const amount = actual === null ? null : actual + cents(row.dataset.fixed);
      row.querySelector('.total').textContent = amount === null ? 'Check amount' : money(amount);
      if (!active.includes(row)) continue;
      const handingOver = row.querySelector('.returned')?.checked;
      if (row.dataset.paymentOnly && !row.querySelector('.payment-only').checked) valid = false;
      if (handingOver) returned++;
      const decision = adjustment.querySelector('select').value;
      if (amount === null || (delta && !decision) || (!amount && !handingOver)) valid = false;
      if (decision === 'concession') {
        if (delta >= 0n) valid = false;
        else concessions -= delta;
      }
      if (decision === 'correction') corrections += delta;
      principal += cents(row.dataset.principal);
      interest += actual || 0n;
      fees += cents(row.dataset.fixed) - cents(row.dataset.principal);
      total += amount || 0n;
    }
    collection = total;
    find('#group-fields').hidden = !single.checked;
    const limit = Number(single.dataset.limit);
    const eligible = active.length >= 2 && active.length <= limit && returned === active.length &&
      active.every(row => row.dataset.date === active[0].dataset.date && cents(row.querySelector('.total').textContent) > 0n);
    if (single.checked && !eligible) valid = false;
    find('#group-help').textContent = !single.checked ? 'Leave unchecked for separate payments.' :
      eligible ? 'One payment. All selected tickets close together or none are saved.' :
      'Select 2 to ' + limit + ' paid tickets on the same date and mark every return. Record zero-balance pickups separately.';
    find('#group-help').classList.toggle('text-danger', single.checked && !eligible);
    const ready = selectable();
    all.checked = ready.length > 0 && ready.every(row => active.includes(row));
    all.indeterminate = !!active.length && !all.checked;
    mark.disabled = !active.length || active.some(row => row.dataset.paymentOnly);
    save.disabled = datesChanged || !valid || !active.length || !confirm.checked;
    find('#breakdown').textContent = active.length + ' selected / ' + returned + ' returns';
    find('#collection-total').textContent = 'Total to collect: INR ' + money(total);
    find('#adjustments').textContent = 'Principal ' + money(principal) + ' / Interest ' + money(interest) +
      ' / Fees ' + money(fees) + (concessions ? ' / Concessions ' + money(concessions) : '') +
      (corrections ? ' / Corrections ' + money(corrections) : '') +
      (valid || (single.checked && !eligible) ? '' : ' - Check amounts, differences and zero-balance returns.');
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
      for (const row of rows) {
        if (row.dataset.done) continue;
        row.querySelector('.include').checked = all.checked && !row.dataset.paymentOnly;
        if (row.dataset.paymentOnly) row.querySelector('.payment-only').checked = false;
      }
    }
    if (target.matches('.payment-only')) {
      target.closest('tr').querySelector('.include').checked = target.checked;
    }
    if (target.matches('.include') && !target.checked) {
      const paymentOnly = target.closest('tr').querySelector('.payment-only');
      if (paymentOnly) paymentOnly.checked = false;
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
  const held = [];
  let collected = 0n;
  let completed = 0;
  function recordSaved(row, result) {
    const ticket = row.querySelector('a');
    const amount = cents(row.dataset.fixed) + cents(row.querySelector('.actual').value);
    collected += amount;
    completed++;
    if (result === 'Paid, still held') held.push(row.dataset.id);
    const item = document.createElement('li');
    item.append(ticket.cloneNode(true), ' \u00b7 ' + row.dataset.date + ' \u00b7 \u20b9' + money(amount) + ' \u00b7 ' + result);
    find('#result-tickets').append(item);
    row.hidden = true;
    row.classList.add('d-none');
  }
  function showResults(finished) {
    const heading = find('#result-title');
    heading.textContent = completed + (completed === 1 ? ' settlement saved' : ' settlements saved') +
      (finished ? '' : '. Review remaining tickets below.');
    const [whole, fraction] = money(collected).split('.');
    find('#result-amount').textContent = collected
      ? '\u20b9' + BigInt(whole).toLocaleString('en-IN') + '.' + fraction + ' collected'
      : 'No additional payment collected';
    const returns = completed - held.length;
    find('#result-custody').textContent = [
      returns ? 'Collateral returned for ' + returns + (returns === 1 ? ' ticket.' : ' tickets.') : '',
      held.length ? held.length + ' paid and awaiting pickup.' : ''
    ].filter(Boolean).join(' ');
    find('#eligible-count').textContent = selectable().length;
    const pickup = find('#review-held');
    if (held.length) {
      pickup.href = location.pathname + '?ids=' + held.join(',');
      pickup.hidden = false;
    }
    find('#result-actions').classList.toggle('d-none', !finished);
    find('#result-actions').classList.toggle('d-flex', finished);
    find('#settlement-result').hidden = false;
    find('#settlement-work').hidden = finished;
    if (finished) {
      heading.focus();
      heading.scrollIntoView({block: 'center'});
    }
  }
  function appendTicket(body, row, prefix = '') {
    body.set(prefix + 'loan_id', row.dataset.id);
    body.set(prefix + 'token', row.dataset.token);
    body.set(prefix + 'day', row.dataset.date);
    body.set(prefix + 'actual', row.querySelector('.actual').value);
    body.set(prefix + 'confirmed', 'on');
    body.set(prefix + 'difference', row.querySelector('.adjust select').value);
    if (row.querySelector('.returned')?.checked) body.set(prefix + 'returned', 'on');
  }
  save.addEventListener('click', async () => {
    if (save.disabled) return;
    update();
    if (save.disabled) return;
    const pending = selected();
    const controls = [...document.querySelectorAll('#settlements select:enabled, #settlements input:enabled, #settlements button:enabled, #dates input:enabled, #dates button:enabled, form[method="post"] button:enabled')];
    controls.forEach(control => { control.disabled = true; });
    let saved = 0;
    let uncertain = false;
    let rejection = '';
    const grouped = single.checked;
    const submissions = grouped ? [pending] : pending.map(row => [row]);
    for (const tickets of submissions) {
      const body = new FormData();
      body.set('csrfmiddlewaretoken', find('[name=csrfmiddlewaretoken]').value);
      if (grouped) {
        body.set('single_payment', 'on');
        body.set('request_key', crypto.randomUUID());
        body.set('paid_by', find('#group-payer').value);
        body.set('payment_reference', find('#group-reference').value);
        body.set('count', tickets.length);
        body.set('total', money(collection));
        tickets.forEach((row, i) => appendTicket(body, row, i + '-'));
      } else {
        appendTicket(body, tickets[0]);
      }
      progress.textContent = grouped ? 'Recording one payment for ' + tickets.length + ' tickets...' :
        'Processing ' + (pending.indexOf(tickets[0]) + 1) + ' of ' + pending.length + ' - ' + saved + ' saved';
      for (const row of tickets) row.querySelector('.outcome').textContent = 'Saving...';
      try {
        const response = await fetch(location.pathname, {method: 'POST', body, redirect: 'error'});
        const result = await response.json();
        if (!response.ok && result.error) {
          if (grouped) rejection = 'No tickets saved. ' + result.error;
          for (const row of tickets) {
            row.querySelector('.outcome').textContent = grouped ? 'Not saved' : result.error;
            if (!grouped) {
              const returned = row.querySelector('.returned');
              if (returned) returned.checked = false;
              row.querySelector('.include').checked = false;
            }
          }
          continue;
        }
        if (!response.ok || !(grouped ? result.batch : result.result)) throw Error();
        if (grouped) {
          const link = document.createElement('a');
          link.href = result.batch;
          link.textContent = 'View single payment and receipts (' + tickets.length + ' tickets)';
          link.className = 'd-block';
          find('#group-links').append(link);
          single.checked = false;
          find('#group-payer').value = '';
          find('#group-reference').value = '';
        }
        for (const row of tickets) {
          row.dataset.done = '1';
          row.querySelector('.include').checked = false;
          saved++;
          recordSaved(row, grouped ? 'Returned' : result.result);
        }
      } catch {
        for (const row of tickets) row.querySelector('.outcome').textContent = 'Result uncertain. Refresh saved progress before continuing.';
        uncertain = true;
        break;
      }
    }
    controls.forEach(control => { control.disabled = !!control.closest('[data-done]'); });
    confirm.checked = false;
    progress.textContent = rejection || (uncertain
      ? saved + ' confirmed. Last result unknown. Stopped. Refresh before retrying.'
      : saved + ' of ' + pending.length + ' saved in this submission. ' +
        (saved === pending.length ? 'Page selection complete.' : 'Review the row errors before selecting again.'));
    const finished = !uncertain && completed === panel.querySelectorAll('tbody tr').length;
    if (completed) showResults(finished);
    if (!finished) {
      if (saved === pending.length) progress.textContent = saved + ' saved. Review the remaining tickets.';
      progress.focus();
    }
    datesChanged ||= uncertain;
    update();
  });
  find('#eligible-count').textContent = selectable().length;
  all.disabled = false;
  update();
})();
