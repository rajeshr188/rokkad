// Exercise shared controllers together: one click must never add two paper rows.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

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
  for (const action of ['preview', 'save_draft', 'confirm']) {
    let prevented = false;
    callbacks.submit({target: form, submitter: {value: action},
      preventDefault() {prevented = true;}, stopImmediatePropagation() {throw new Error('unexpected interception');}});
    assert.equal(prevented, false, action);
  }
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
