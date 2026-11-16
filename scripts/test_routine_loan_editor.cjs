// Exercise shared controllers together: one click must never add two paper rows.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

test('one number section switches locally between generated and required original number', () => {
  const listeners = {};
  let focused = 0, fetched = 0;
  const choice = {checked: false, matches: selector => selector === '[data-existing-loan-intent]'};
  const original = {}, generated = {}, number = {value: '', focus() {focused++;}};
  const nodes = {'[data-existing-loan-intent]': choice, '[data-original-loan-details]': original,
    '[data-new-loan-number]': generated, '[data-original-loan-number]': number};
  const form = {querySelector: selector => nodes[selector] || null};
  const root = {contains: () => true, querySelector: selector => selector === '#new-loan-form' ? form : null};
  vm.runInNewContext(fs.readFileSync('static/js/loan-entry.js', 'utf8'), {
    document: {querySelector: () => root, addEventListener(name, callback) {(listeners[name] ||= []).push(callback);}},
    window: {}, fetch() {fetched++;},
  });
  listeners.DOMContentLoaded.forEach(callback => callback());
  assert.equal(original.hidden, true);
  assert.equal(generated.hidden, false);
  assert.equal(number.disabled, true);
  assert.equal(number.required, false);
  choice.checked = true;
  listeners.change[0]({target: choice});
  assert.equal(original.hidden, false);
  assert.equal(generated.hidden, true);
  assert.equal(number.disabled, false);
  assert.equal(number.required, true);
  assert.equal(focused, 1);
  number.value = 'BOOK-0042';
  choice.checked = false;
  listeners.change[0]({target: choice});
  assert.equal(number.disabled, true, 'an inactive original number cannot submit as paper intent');
  assert.equal(number.value, 'BOOK-0042', 'the local choice does not destroy typed input');
  assert.equal(fetched, 0, 'choosing intent alone neither replaces the editor nor saves a loan');
});

for (const purpose of ['direct', 'paper']) {
  test(`${purpose}: add/remove once, preserve deleted rows and sum active principal`, () => {
    const node = () => ({events: {}, dataset: {}, addEventListener(name, fn) {
      (this.events[name] ||= []).push(fn);
    }, dispatchEvent(event) { for (const fn of this.events[event.type] || []) fn(event); }});
    const form = node(), container = node(), add = node();
    const total = {value: '1'}, principal = {value: ''};
    const row = () => {
      const deletion = {checked: false}, amount = {value: '1000'};
      return {hidden: false, querySelector(selector) {
        return selector.includes('DELETE') ? deletion : selector.includes('allocated_principal') ? amount : {focus() {}};
      }};
    };
    const rows = [row()];
    container.closest = () => form;
    container.querySelectorAll = () => rows;
    container.insertAdjacentHTML = () => { rows.push(row()); container.lastElementChild = rows.at(-1); };
    form.querySelectorAll = selector => selector === '[data-collateral-form]' ? rows : [];
    form.querySelector = () => null;
    form.elements = {namedItem: name => name === 'principal' ? principal : {value: '', checked: false}};
    const ids = {'collateral-formset': container, 'add-collateral': add,
      'empty-collateral-form': {innerHTML: '__prefix__'}, 'id_collateral-TOTAL_FORMS': total};
    const context = {Event, document: {getElementById: id => ids[id],
      querySelector: () => purpose === 'paper' ? form : null,
      addEventListener: (name, fn) => { if (name === 'DOMContentLoaded') fn(); }}};
    vm.runInNewContext(fs.readFileSync('static/js/pawn-collateral-editor.js', 'utf8'), context);
    vm.runInNewContext(fs.readFileSync('static/js/paper-entry.js', 'utf8'), context);
    context.initPawnCollateralEditor(); // Reinitializing the same root cannot duplicate handlers.
    add.dispatchEvent(new Event('click'));
    assert.equal(rows.length, 2);
    assert.equal(total.value, '2');
    if (purpose === 'paper') assert.equal(principal.value, '2000.00');
    container.dispatchEvent({type: 'click', target: {closest: () => ({closest: () => rows[1]})}});
    assert.equal(rows[1].querySelector('DELETE').checked, true);
    assert.equal(rows[1].hidden, true);
    assert.equal(total.value, '2', 'deleted row indices stay stable for photos and review');
    if (purpose === 'paper') assert.equal(principal.value, '1000.00');
    total.value = '100';
    add.dispatchEvent(new Event('click'));
    assert.equal(rows.length, 2, 'do not add beyond the supported 100 rows');
  });
}

test('saved completed-payout review uses ordinary POST and redirect without intercepting files', () => {
  const callbacks = {};
  const form = {dataset: {}, matches: () => true,
    querySelector: selector => selector.includes('prepare_completed') ? {value: '1'} : null};
  const root = {matches: () => true, querySelector: () => form};
  vm.runInNewContext(fs.readFileSync('static/js/loan-entry.js', 'utf8'), {
    document: {querySelector: () => root, addEventListener: (name, callback) => {callbacks[name] = callback;}},
  });
  for (const action of ['review', 'save', 'preview', 'save_draft', 'confirm']) {
    let prevented = false;
    callbacks.submit({target: form, submitter: {value: action},
      preventDefault() {prevented = true;}, stopImmediatePropagation() {throw new Error('unexpected interception');}});
    assert.equal(prevented, false, action);
  }
});

test('original loan details carry entered fields and retain the selected photo input', async () => {
  const listeners = {};
  const photoName = 'collateral-0-photograph';
  const file = {name: 'chain.jpg'};
  const photoInput = {name: photoName, files: {length: 1, 0: file}};
  const originalNumber = {name: 'number', value: 'BOOK-0042',
    matches: selector => selector === '[data-original-loan-number]'};
  const fields = new Map([
    ['number', originalNumber.value],
    ['borrower', '42'], ['series', '7'], ['tenure_months', '9'],
    [photoName, file],
  ]);
  class FormDataFake {
    constructor() { this.values = new Map(fields); }
    set(name, value) { this.values.set(name, value); }
    delete(name) { this.values.delete(name); }
    get(name) { return this.values.get(name); }
    has(name) { return this.values.has(name); }
  }
  const form = {dataset: {}, getAttribute: () => '/fictional-entry/',
    querySelectorAll: selector => selector === 'input[type=file]' ? [photoInput] : []};
  const entryStatus = {textContent: ''};
  let activeRoot;
  const root = {
    matches: () => true,
    contains: () => true,
    querySelector: selector => selector === '#new-loan-form' ? form
      : selector === '[data-entry-status]' ? entryStatus : null,
    replaceWith: replacement => { activeRoot = replacement; },
  };
  activeRoot = root;
  const restored = [];
  const replacementPhoto = {name: photoName, replaceWith: input => restored.push(input)};
  const replacementStatus = {textContent: 'Updated'};
  const replacement = {
    querySelectorAll: selector => selector === 'input[type=file]' ? [replacementPhoto] : [],
    querySelector: selector => selector === '[data-entry-status]' ? replacementStatus : null,
  };
  let submitted, resolveFetch;
  const context = {
    AbortController,
    DOMParser: class {parseFromString() { return {querySelector: () => replacement}; }},
    Event,
    FormData: FormDataFake,
    document: {
      querySelector: () => activeRoot,
      addEventListener: (name, callback) => { (listeners[name] ||= []).push(callback); },
      dispatchEvent: event => { for (const callback of listeners[event.type] || []) callback(event); },
    },
    fetch: (url, options) => {
      submitted = {url, body: options.body};
      return new Promise(resolve => { resolveFetch = resolve; });
    },
    window: {},
  };
  vm.runInNewContext(fs.readFileSync('static/js/loan-entry.js', 'utf8'), context);
  listeners.change[0]({target: {...originalNumber, value: '   '}});
  assert.equal(submitted, undefined, 'blank original details do not replace the editor');
  listeners.change[0]({target: originalNumber});
  assert.equal(submitted.url, '/fictional-entry/');
  assert.equal(submitted.body.get('action'), 'entry_change');
  assert.equal(submitted.body.get('number'), 'BOOK-0042');
  assert.equal(submitted.body.get('borrower'), '42');
  assert.equal(submitted.body.get('series'), '7');
  assert.equal(submitted.body.get('tenure_months'), '9');
  assert.equal(submitted.body.has(photoName), false, 'photos stay in the live input, not the switch request');

  resolveFetch({ok: true, text: async () => '<server-rendered-editor>'});
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(activeRoot, replacement);
  assert.deepEqual(restored, [photoInput], 'the exact selected file input moves into the replacement editor');
});

test('completed amounts discard stale replies and expose a retry after failure without losing input', async () => {
  const handlers = {}, pending = [];
  let timer, replacements = 0;
  const amount = {textContent: ''};
  const terms = {querySelector: () => null, replaceWith() {replacements++; amount.textContent = 'Server-calculated proceeds';}};
  const fields = {series_id: {value: '1'}, date: {value: '2026-10-20'}};
  const form = {dataset: {}, elements: {namedItem: name => fields[name]},
    getAttribute: () => '/fictional-entry/', addEventListener: (name, callback) => {handlers[name] = callback;},
    querySelectorAll: () => [], dispatchEvent() {},
    querySelector: selector => selector === '[data-completed-amounts-content]' ? amount : selector === '#standing-terms' ? terms : null};
  const response = {querySelector: selector => selector === '#standing-terms' ? {querySelector: () => null} : null, getElementsByName: () => []};
  vm.runInNewContext(fs.readFileSync('static/js/paper-entry.js', 'utf8'), {
    document: {querySelector: () => form, addEventListener: (name, callback) => {if (name === 'DOMContentLoaded') callback();}},
    FormData: class {set() {}}, Event,
    fetch: () => new Promise((resolve, reject) => {pending.push({resolve, reject});}),
    DOMParser: class {parseFromString() {return response;}},
    setTimeout: callback => {timer = callback;}, clearTimeout: () => {timer = null;},
  });
  const flush = () => new Promise(resolve => setImmediate(resolve));
  assert.match(amount.textContent, /Calculating/);
  handlers.input({target: {name: 'collateral-0-allocated_principal'}});
  assert.match(amount.textContent, /Details changed/);
  pending[0].resolve({ok: true, text: async () => ''});
  await flush();
  assert.equal(replacements, 0, 'an old calculation cannot restore outdated amounts');
  handlers.change({target: {name: 'collateral-0-allocated_principal'}});
  timer();
  pending[1].reject(new Error('offline'));
  await flush();
  assert.match(amount.textContent, /Recalculate to retry/);
  handlers.click({preventDefault() {}, target: {closest: selector => selector === '[data-recalculate-completed]'}});
  pending[2].resolve({ok: true, text: async () => ''});
  await flush();
  assert.equal(replacements, 1);
  assert.equal(amount.textContent, 'Server-calculated proceeds');
  assert.equal(fields.date.value, '2026-10-20');
});
