(() => {
  'use strict';
  const form = document.getElementById('jentry');
  const review = document.getElementById('review');
  const save = document.getElementById('save');
  let token = '', revision = 0, counter = 1;
  const clear = () => {
    if (!form) return;
    revision++;
    token = '';
    review.replaceChildren();
    save.hidden = true;
    document.getElementById('jerror').textContent = '';
    syncFields();
  };
  function syncFields() {
    for (const block of form.querySelectorAll('[data-when]')) {
      const [name, value] = block.dataset.when.split('=');
      block.hidden = form.elements.namedItem(name)?.value !== value;
    }
    for (const field of form.querySelectorAll('input,select')) {
      field.disabled = Boolean(field.closest('[hidden], details[data-optional]:not([open])'));
    }
  }
  async function populate(input) {
    const keyField = input.nextElementSibling;
    const list = keyField.nextElementSibling;
    const status = list.nextElementSibling;
    clearTimeout(input.timer);
    input.request?.abort();
    input.request = null;
    input.removeAttribute('aria-busy');
    showOptions(input, false);
    list.replaceChildren();
    const selected = keyField.dataset.selected;
    keyField.value = '';
    input.title = '';
    status.textContent = '';
    const url = new URL(input.dataset.find, location.href);
    url.searchParams.set('q', selected ? '' : input.value);
    url.searchParams.set('party',input.form.elements.party?.value || '');
    const name = keyField.name;
    const fields = input.form.elements;
    const kind = input.form.dataset.kind;
    const side = fields.side?.value || kind;
    let unit = '';
    if (name === 'cash_target') unit = 'INR';
    if (name === 'metal_stock' || name === 'metal_target') {
      unit = name === 'metal_target' && form.querySelector('[data-conversion]')?.open
        ? 'INR' : fields.metal_unit.value;
    }
    if (name === 'fix_target') unit = fields.fix_unit.value;
    if (name === 'target' && kind === 'fix') unit = fields.unit.value;
    if (unit) url.searchParams.set('unit', unit);
    if (name.endsWith('target') || name === 'credit') {
      if (!fields.party.value) {
        if (document.activeElement === input) status.textContent = 'Choose a Party first.';
        return;
      }
      if (side === 'pay' || side === 'receive') url.searchParams.set('side', side);
      if (fields.day.value) url.searchParams.set('day', fields.day.value);
      if (kind === 'offset' && name === 'target' && fields.credit.value) {
        url.searchParams.set('against', fields.credit.value);
      }
    }
    if (selected) url.searchParams.set('selected',selected);
    input.setAttribute('aria-busy','true');
    const request = input.request = new AbortController();
    try {
      const response = await fetch(url, {signal: request.signal});
      if (!response.ok) throw Error();
      const rows = await response.json();
      if (request !== input.request) return;
      for (const [key,text] of rows) {
        const option = document.createElement('div');
        option.setAttribute('role','option');
        option.id = list.id + '-' + key;
        option.dataset.key = key;
        option.textContent = text;
        list.append(option);
        if (String(key) === selected) {
          keyField.value = selected;
          input.value = input.title = text;
        }
      }
      if (selected && !keyField.value) {
        input.value = 'Unavailable';
        status.textContent = 'The selected record is no longer eligible.';
      } else if (!rows.length && (input.value || document.activeElement === input)) {
        status.textContent = 'No matches. Try another search.';
      }
      if (document.activeElement === input) {
        if (input.acceptSingle && rows.length === 1) choose(input,list.firstElementChild);
        else showOptions(input, true);
      }
      input.acceptSingle = false;
      if (name === 'party' && keyField.value) balances();
      if (name === 'credit' && keyField.value) refresh('target');
      const split = form?.querySelector('[data-alloc="'+name+'"]');
      if (split) {
        // Keep entered splits when filtering a long list within this Party.
        const keep = new Map();
        const party = input.form.elements.party?.value || '';
        if (split.dataset.party === party) {
          for (const field of split.querySelectorAll('input')) {
            if (field.value) keep.set(field.name,field.closest('label'));
          }
        }
        split.dataset.party = party;
        split.replaceChildren(...keep.values());
        for (const [key,text] of rows) {
          const label=document.createElement('label');
          label.textContent=text;
          const amount=document.createElement('input');
          amount.name=name.replace(/target$/, 'allocate_'+key);
          if (keep.has(amount.name)) continue;
          amount.inputMode='decimal';
          label.append(amount);
          split.append(label);
        }
        // A suggestion list arriving late must not discard a review or an error.
        syncFields();
      }
    } catch {
      if (!request.signal.aborted) {
        input.acceptSingle = false;
        status.textContent = 'Search failed. Click to retry.';
      }
    } finally {
      if (request === input.request) {
        input.request = null;
        input.removeAttribute('aria-busy');
      }
    }
  }
  function refresh(name) {
    const key = form?.elements.namedItem(name);
    if (!key) return;
    key.dataset.selected = '';
    const input = key.previousElementSibling;
    input.value = '';
    input.acceptSingle = false;
    form.querySelector('[data-alloc="'+name+'"]')?.replaceChildren();
    populate(input);
  }
  function balances() {
    form?.querySelectorAll('[data-find$="/target/"], [data-find$="/credit/"]').forEach(populate);
  }
  function showOptions(input, visible) {
    const list = input.parentElement.querySelector('[role=listbox]');
    list.hidden = !visible || !list.childElementCount;
    input.setAttribute('aria-expanded', String(!list.hidden));
    input.removeAttribute('aria-activedescendant');
    list.querySelector('[aria-selected=true]')?.setAttribute('aria-selected', 'false');
    if (!list.hidden) {
      const box = input.getBoundingClientRect();
      list.classList.toggle('above', innerHeight - box.bottom < 220 && box.top > 240);
      list.scrollTop = 0;
    }
  }
  function choose(input, option) {
    const key = input.nextElementSibling;
    key.value = key.dataset.selected = option.dataset.key;
    input.value = input.title = option.textContent;
    input.setSelectionRange(0, 0);
    input.parentElement.querySelector('[role=status]').textContent = '';
    showOptions(input, false);
    key.dispatchEvent(new Event('input', {bubbles:true}));
    key.dispatchEvent(new Event('change', {bubbles:true}));
  }
  function setup(root) {
    for (const input of root.querySelectorAll('[data-find]')) {
      const key = input.nextElementSibling;
      const list = key.nextElementSibling;
      list.id = 'matches-' + key.name;
      input.setAttribute('aria-controls', list.id);
      input.addEventListener('focus', () => {
        if (key.value) input.select();
        if (list.childElementCount) showOptions(input, true);
        else if (!input.request && !list.nextElementSibling.textContent) populate(input);
      });
      input.addEventListener('click', () => {
        if (list.hidden && !input.request) populate(input);
      });
      input.addEventListener('blur', () => {
        input.acceptSingle = false;
        showOptions(input, false);
      });
      list.addEventListener('mousedown', event => event.preventDefault());
      list.addEventListener('click', event => {
        if (event.target.dataset.key) choose(input, event.target);
      });
      input.addEventListener('input', () => {
        input.acceptSingle = false;
        input.title = '';
        input.request?.abort();
        input.request = null;
        input.removeAttribute('aria-busy');
        list.replaceChildren();
        showOptions(input, false);
        if (key.value || key.dataset.selected) {
          key.value = key.dataset.selected = '';
          key.dispatchEvent(new Event('change', {bubbles:true}));
        }
        list.nextElementSibling.textContent = '';
        clearTimeout(input.timer);
        input.timer = setTimeout(() => populate(input), 220);
      });
      input.addEventListener('keydown', event => {
        if (event.isComposing) return;
        const active = list.querySelector('[aria-selected=true]');
        if (event.key === 'Escape' && !list.hidden) {
          event.preventDefault();
          showOptions(input, false);
        } else if (event.key === 'Enter') {
          event.preventDefault();
          // Scanners often send Enter before the stock search has returned.
          if (key.name.endsWith('stock') && !key.value && input.value.trim() && !list.childElementCount) {
            input.acceptSingle = true;
            if (!input.request) populate(input);
            return;
          }
          const only = list.childElementCount === 1 && input.value.trim() && list.firstElementChild;
          if (!list.hidden && (active || only)) choose(input, active || only);
          else showOptions(input, true);
        } else if (['ArrowDown','ArrowUp'].includes(event.key)) {
          event.preventDefault();
          showOptions(input, true);
          const option = event.key === 'ArrowDown'
            ? active?.nextElementSibling || list.firstElementChild
            : active?.previousElementSibling || list.lastElementChild;
          if (!option) return;
          option.setAttribute('aria-selected', 'true');
          input.setAttribute('aria-activedescendant', option.id);
          option.scrollIntoView({block:'nearest',behavior:'instant'});
        }
      });
      if (key.dataset.selected && !key.name.endsWith('target')) populate(input);
    }
  }
  const original = form?.querySelector('[data-item]')?.cloneNode(true);
  setup(document);
  // A blank target means oldest first. Typed text is never a record identifier.
  document.querySelector('.jlookup')?.closest('form').addEventListener('submit', event => {
    for (const input of event.currentTarget.querySelectorAll('[data-find]:enabled')) {
      const key = input.nextElementSibling;
      if (key.value || (!key.dataset.selected && !input.value.trim())) continue;
      const split = form?.querySelector('[data-alloc="'+key.name+'"]');
      if (!key.dataset.selected && split && [...split.querySelectorAll('input:enabled')].some(el => el.value)) continue;
      event.preventDefault();
      event.stopImmediatePropagation();
      const panel = input.closest('details:not([open])');
      if (panel) panel.open = true;
      const status = input.parentElement.querySelector('[role=status]');
      status.textContent = input.request
        ? 'Still searching. Check the result before continuing.'
        : 'Choose a matching record or clear the search.';
      input.focus();
      return;
    }
  });
  function setupReport(root) {
    root.querySelector('[data-print]')?.addEventListener('click', () => window.print());
    // The full table stays available for printing and without JavaScript.
    root.querySelectorAll('.jregister tbody tr').forEach(row => {
      const actions = row.querySelector('.jactions');
      if (!actions || !row.querySelector('.jmore')) return;
      const toggle = document.createElement('button');
      toggle.type = 'button';
      toggle.className = 'btn btn-link jtoggle';
      toggle.textContent = 'Details';
      toggle.setAttribute('aria-expanded', 'false');
      toggle.onclick = () => {
        const open = row.classList.toggle('expanded');
        toggle.setAttribute('aria-expanded', String(open));
        toggle.textContent = open ? 'Less' : 'Details';
      };
      actions.append(toggle);
      row.classList.add('collapsible');
    });
  }
  setupReport(document);
  document.addEventListener('htmx:afterSwap', event => {
    if (event.detail.target.id === 'stock-results') setupReport(event.detail.elt);
  });
  if (!form) return;
  form.querySelector('#add-item')?.addEventListener('click', e => {
    const item = original.cloneNode(true);
    item.removeAttribute('id');
    item.innerHTML = item.innerHTML.replaceAll('item1_', 'item'+(++counter)+'_');
    for (const el of item.querySelectorAll('[data-selected]')) el.dataset.selected = '';
    const remove = document.createElement('button');
    remove.type = 'button'; remove.className = 'btn btn-outline-danger'; remove.textContent = 'Remove line';
    remove.onclick = () => { item.remove(); clear(); };
    item.append(remove);
    e.target.before(item); setup(item); clear();
  });
  function livePrice(event) {
    const item = event.target.closest('[data-item]');
    const output = item?.querySelector('output[data-estimate]');
    if (!output) return;
    clearTimeout(output.timer);
    output.request?.abort();
    output.textContent = '';
    output.timer = setTimeout(async () => {
      const body = new FormData();
      body.append('csrfmiddlewaretoken',form.elements.csrfmiddlewaretoken.value);
      for (const field of item.querySelectorAll('input[name]:enabled,select[name]:enabled')) {
        if (field.type !== 'checkbox' || field.checked) body.append(field.name,field.value);
      }
      const request = output.request = new AbortController();
      try {
        const response = await fetch(output.dataset.estimate,{method:'POST',body,signal:request.signal});
        const result = await response.json();
        if (request === output.request) output.textContent = result.summary;
      } catch {
        if (!request.signal.aborted) output.textContent = 'Review to check the final amounts.';
      }
    }, 350);
  }
  form.addEventListener('input',clear);
  form.addEventListener('input',livePrice);
  form.addEventListener('change',e => {
    if (e.target.name === 'party') {
      form.querySelectorAll('[data-selected][name$="target"],[data-selected][name="credit"]').forEach(el => {
        el.dataset.selected = ''; el.value = ''; el.previousElementSibling.value = '';
      });
      form.querySelectorAll('[data-alloc]').forEach(el => el.replaceChildren());
      balances();
    }
    const field = e.target.name;
    if (field === 'metal_unit') { refresh('metal_target'); refresh('metal_stock'); }
    if (field === 'fix_unit') refresh('fix_target');
    if (field === 'unit' || field === 'side' || field === 'credit') refresh('target');
    if (field === 'day') balances();
    clear();
  });
  form.addEventListener('toggle',e => {
    if (e.target.matches('[data-conversion]')) refresh('metal_target');
    if (e.target.matches('details[data-optional]')) clear();
  },true);
  clear();
  form.addEventListener('submit',async event => {
    event.preventDefault();
    if (form.dataset.busy) return;
    const data = new FormData(form);
    if (event.submitter === save && token) data.set('token',token);
    const current = revision;
    form.dataset.busy = 'yes';
    const button = event.submitter;
    if (button) button.disabled = true;
    try {
      const response = await fetch(location.href,{method:'POST',body:data});
      const result = await response.json();
      if (result.url) { location.assign(result.url); return; }
      if (current !== revision) return;
      if (!response.ok) throw new Error(result.error);
      token = result.token;
      review.replaceChildren();
      const heading = document.createElement('h2');
      heading.textContent = 'Review before saving';
      review.append(heading);
      for (const [label,text] of result.rows) {
        const line = document.createElement('div');
        line.className = 'jrow';
        const strong = document.createElement('strong');
        strong.textContent = label;
        const value = document.createElement('span');
        value.textContent = text;
        line.append(strong,value);
        review.append(line);
      }
      save.hidden = false;
      review.tabIndex = -1;
      review.focus({preventScroll:true});
      review.scrollIntoView({behavior:'instant',block:'start'});
    } catch (error) {
      clear();
      document.getElementById('jerror').textContent = error instanceof SyntaxError ?
        'Could not verify the result. Check your register before retrying.' : error.message;
      const message = document.getElementById('jerror');
      message.focus({preventScroll:true});
      message.scrollIntoView({behavior:'instant',block:'center'});
    } finally {
      delete form.dataset.busy;
      if (button) button.disabled = false;
    }
  });
  // The entry endpoint returns JSON. Only allow submission once we can handle it.
  form.querySelector('#review-button').disabled = false;
  form.querySelector('#review-loading')?.remove();
})();
