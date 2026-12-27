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
    const select = input.nextElementSibling;
    const url = new URL(input.dataset.find, location.href);
    url.searchParams.set('q',input.value);
    url.searchParams.set('party',input.form.elements.party?.value || '');
    const name = select.name;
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
      if (side === 'pay' || side === 'receive') url.searchParams.set('side', side);
      if (fields.day.value) url.searchParams.set('day', fields.day.value);
      if (kind === 'offset' && name === 'target' && fields.credit.value) {
        url.searchParams.set('against', fields.credit.value);
      }
    }
    const selected = select.dataset.selected;
    input.request?.abort();
    if (selected) url.searchParams.set('selected',selected);
    select.setAttribute('aria-busy','true');
    const request = input.request = new AbortController();
    try {
      const response = await fetch(url, {signal: request.signal});
      if (!response.ok) throw Error();
      const rows = await response.json();
      if (request !== input.request) return;
      select.length = 1;
      for (const [key,text] of rows) select.add(new Option(text,key,false,String(key) === selected));
      if (selected && !select.value) select.add(new Option('No longer available','',false,true));
      if (name === 'party') balances();
      if (name === 'credit' && select.value) refresh('target');
      const split = form?.querySelector('[data-alloc="'+select.name+'"]');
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
          amount.name=select.name.replace(/target$/, 'allocate_'+key);
          if (keep.has(amount.name)) continue;
          amount.inputMode='decimal';
          label.append(amount);
          split.append(label);
        }
        // A suggestion list arriving late must not discard a review or an error.
        syncFields();
      }
    } catch {
      if (!request.signal.aborted) select.options[0].text = 'Search failed. Try again.';
    } finally {
      if (request === input.request) select.removeAttribute('aria-busy');
    }
  }
  function refresh(name) {
    const select = form?.elements.namedItem(name);
    if (!select) return;
    select.dataset.selected = '';
    select.length = 1;
    const input = select.previousElementSibling;
    input.value = '';
    form.querySelector('[data-alloc="'+name+'"]')?.replaceChildren();
    populate(input);
  }
  function balances() {
    document.querySelectorAll('input[data-find$="/target/"], input[data-find$="/credit/"]').forEach(populate);
  }
  function setup(root) {
    for (const input of root.querySelectorAll('[data-find]')) {
      let timer;
      input.addEventListener('input', () => {
        input.request?.abort();
        input.nextElementSibling.length = 1;
        input.nextElementSibling.dataset.selected = '';
        clearTimeout(timer);
        timer = setTimeout(() => populate(input),250);
      });
      populate(input);
    }
  }
  setup(document);
  document.querySelector('[data-print]')?.addEventListener('click', () => window.print());
  // The full table stays available for printing and without JavaScript.
  document.querySelectorAll('.jregister tbody tr').forEach(row => {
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
  if (!form) return;
  const original = form.querySelector('[data-item]')?.cloneNode(true);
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
      form.querySelectorAll('select[name$="target"],select[name="credit"]').forEach(el => {
        el.dataset.selected = ''; el.value = '';
      });
      form.querySelectorAll('[data-alloc]').forEach(el => el.replaceChildren());
      balances();
    }
    const field = e.target.name;
    if (e.target.matches('select[data-selected]')) e.target.dataset.selected = e.target.value;
    if (field === 'metal_unit') { refresh('metal_target'); refresh('metal_stock'); }
    if (field === 'fix_unit') refresh('fix_target');
    if (field === 'unit' || field === 'side' || field === 'credit') refresh('target');
    if (field === 'day') {
      form.querySelectorAll('select[name$="target"],select[name="credit"]').forEach(el => {
        el.dataset.selected = el.value;
      });
      balances();
    }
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
    // An unavailable preselected bill must not default to oldest first.
    for (const select of form.querySelectorAll('select[data-selected]:enabled')) {
      if (select.dataset.selected && !select.value) {
        document.getElementById('jerror').textContent = select.hasAttribute('aria-busy')
          ? 'Loading the selected record. Review again when it appears.'
          : 'The selected record is unavailable. Search for an eligible record.';
        select.focus();
        return;
      }
    }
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
})();
