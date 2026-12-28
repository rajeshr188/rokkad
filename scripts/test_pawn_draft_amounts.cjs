const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const vm = require('node:vm');
const source = readFileSync('static/js/pawn-draft-amounts.js', 'utf8');
const flush = () => new Promise(resolve => setImmediate(resolve));

function harness({payoutReview = false} = {}) {
  const node = () => ({dataset: {}, events: {}, attrs: {},
    addEventListener(name, fn) { this.events[name] = fn; },
    setAttribute(name, value) { this.attrs[name] = value; },
    replaceChildren(child) { this.child = child; }});
  const form = node(), content = node(), button = node(), container = node();
  const payout = node();
  const strip = {hidden: true, querySelector: selector => selector === '[data-payout-amount]' ? payout : null};
  const counter = {querySelector: selector => selector === '[data-payout-strip]' ? strip : null};
  form.closest = selector => payoutReview && selector === '.loan-counter' ? counter : null;
  form.dataset = {liveAmounts: '/w/demo/loans/internal/draft-amounts/', draftId: '42'};
  if (payoutReview) form.dataset.payoutReview = 'true';
  form.isConnected = true;
  const values = {series: '1', loan_date: '2026-10-19',
    'collateral-TOTAL_FORMS': '1', 'collateral-INITIAL_FORMS': '1',
    csrfmiddlewaretoken: 'csrf', submission_token: 'never-send', borrower: 'private-party'};
  const inputs = Object.fromEntries(Object.entries(values).map(([name, value]) => [name, {name, value}]));
  const fields = Object.fromEntries(Object.entries({metal: 'GOLD', gross_weight: '10',
    net_weight: '9', purity_percentage: '75', latest_appraised_value: '50000',
    allocated_principal: '10000', quantity: '1', interest_rate_override: '',
    interest_override_reason: '', collateral_item_id: '7', description: 'Private description',
    photograph: ''}).map(([key, value]) => [key, {name: `collateral-0-${key}`, value}]));
  fields.DELETE = {checked: false};
  fields.photograph.files = [{name: 'private-photo.jpg'}];
  const appraisal = {dataset: {policyRequired: 'true'}};
  const row = {querySelector(selector) {
    if (selector === '[data-direct-appraisal]') return appraisal;
    const match = selector.match(/-([^"\]]+)"\]/);
    return match ? fields[match[1]] : null;
  }};
  container.querySelectorAll = () => [row];
  form.elements = {namedItem: name => inputs[name]};
  form.querySelector = selector => ({'[data-amounts-content]': content,
    '[data-recalculate]': button, '#collateral-formset': container})[selector];
  const pending = [], timers = new Map();
  let nextTimer = 0, ready;
  const document = {querySelector: () => form, createElement: () => node(),
    addEventListener(name, fn) { if (name === 'DOMContentLoaded') ready = fn; }};
  const context = {document, window: {}, URLSearchParams, AbortController,
    MutationObserver: class {observe() {}},
    setTimeout(fn, delay) { const id = ++nextTimer; timers.set(id, {fn, delay}); return id; },
    clearTimeout(id) { timers.delete(id); },
    fetch(url, options) { return new Promise((resolve, reject) => pending.push({url, options, resolve, reject})); },
    DOMParser: class {parseFromString(text) {
      const data = JSON.parse(text);
      const result = {dataset: data, textContent: data.label, querySelector(selector) {
        if (selector === '[name=payout_review]' && payoutReview) return {value: 'review'};
        if (selector === '[data-net-payout]') return {textContent: data.label};
        return null;
      }};
      return {querySelector: () => data.valid === false ? null : result};
    }},
  };
  vm.runInNewContext(source, context);
  ready();
  const tick = () => {
    for (const [id, task] of timers) if (task.delay === 450) { timers.delete(id); task.fn(); }
  };
  const complete = async (call, state = 'calculated', label = 'server amounts') => {
    call.resolve({ok: true, text: async () => JSON.stringify({
      requestKey: call.options.body.get('request_key'), state, label,
    })});
    await flush();
  };
  return {form, content, button, fields, inputs, pending, tick, complete, context, strip, payout,
    state: () => content.child?.dataset.state,
    change: () => form.events.input(),
    retry: () => button.events.click({preventDefault() {}})};
}

test('automatic quote is debounced, server-owned, and excludes files and borrower/token data', async () => {
  const h = harness();
  assert.equal(h.state(), 'calculating');
  assert.equal(h.pending.length, 0);
  h.tick();
  const call = h.pending.shift();
  assert.equal(call.options.method, 'POST');
  assert.equal(call.options.body.get('collateral-0-allocated_principal'), '10000');
  assert.equal(call.options.body.get('collateral-0-description'), 'Item 1');
  assert.equal(call.options.body.get('csrfmiddlewaretoken'), 'csrf');
  for (const key of ['borrower', 'submission_token', 'collateral-0-photograph']) {
    assert.equal(call.options.body.has(key), false);
  }
  await h.complete(call, 'calculated', 'Server says ₹9,777');
  assert.equal(h.content.child.textContent, 'Server says ₹9,777');
  assert.equal(h.content.attrs['aria-busy'], 'false');
  h.inputs.borrower.value = 'other';
  h.change(); h.tick();
  assert.equal(h.pending.length, 0, 'nonfinancial edits do not request another quote');
});

test('current-state quote carries the form reference and replaces stale figures while recalculating', async () => {
  const h = harness({payoutReview: true});
  h.tick();
  const call = h.pending.shift();
  assert.equal(call.options.body.get('submission_token'), 'never-send');
  assert.equal(call.options.body.has('borrower'), false);
  await h.complete(call, 'calculated', 'previous payout');
  assert.equal(h.state(), 'calculated');
  assert.equal(h.strip.hidden, false);
  assert.equal(h.payout.textContent, 'previous payout');
  h.fields.allocated_principal.value = '9500';
  h.change();
  assert.equal(h.state(), 'calculating');
  assert.doesNotMatch(h.content.child.textContent, /previous payout/);
  assert.equal(h.payout.textContent, 'Updating');
});

test('old response cannot restore figures after a required value is cleared', async () => {
  const h = harness(); h.tick(); const old = h.pending.shift();
  h.fields.allocated_principal.value = ''; h.change();
  assert.equal(h.state(), 'incomplete');
  assert.equal(old.options.signal.aborted, true);
  await h.complete(old, 'calculated', 'outdated');
  assert.equal(h.state(), 'incomplete');
  assert.doesNotMatch(h.content.child.textContent, /outdated/);
});

test('out-of-order responses, including aborted requests, cannot overwrite the latest estimate', async () => {
  const h = harness(); h.tick(); const old = h.pending.shift();
  h.fields.allocated_principal.value = '11500'; h.change(); h.tick();
  const fresh = h.pending.shift();
  assert.equal(fresh.options.body.get('collateral-0-allocated_principal'), '11500');
  await h.complete(fresh, 'calculated', 'current ₹11,500');
  await h.complete(old, 'calculated', 'old ₹10,000');
  assert.equal(h.content.child.textContent, 'current ₹11,500');
});

test('failure exposes Recalculate, retains selected photos and never submits the form', async () => {
  const h = harness(); h.tick();
  const files = h.fields.photograph.files;
  h.pending.shift().reject(new Error('offline')); await flush();
  assert.equal(h.state(), 'attention');
  assert.match(h.content.child.textContent, /Recalculate/);
  assert.equal(h.button.type, 'button');
  assert.equal(h.form.events.submit, undefined, 'no submit or dirty-guard disarming');
  h.retry();
  await h.complete(h.pending.shift());
  assert.equal(h.state(), 'calculated');
  assert.equal(h.fields.photograph.files, files);
});

test('deleting the last row hides the quote, and detached entry forms ignore late responses', async () => {
  const h = harness(); h.tick(); const call = h.pending.shift();
  h.fields.DELETE.checked = true; h.change();
  await h.complete(call);
  assert.equal(h.state(), 'incomplete');
  h.fields.DELETE.checked = false; h.change(); h.tick();
  h.form.isConnected = false;
  await h.complete(h.pending.shift());
  assert.equal(h.state(), 'calculating');
});

test('server validation and unexpected authentication responses never display a successful estimate', async () => {
  const h = harness(); h.tick();
  await h.complete(h.pending.shift(), 'attention', 'Principal exceeds the loan limit');
  assert.equal(h.state(), 'attention');
  h.retry(); h.pending.shift().resolve({ok: true, text: async () => '<html>Sign in</html>'});
  await flush();
  assert.equal(h.state(), 'attention');
  assert.match(h.content.child.textContent, /calculation unavailable/);
  h.context.initPawnDraftAmounts();
  assert.equal(h.pending.length, 0, 'entry initialization is idempotent');
});

test('slow price check coalesces automatic preview and uses the latest amount', () => {
  const h = harness();
  h.form.dataset.rateCheckPending = 'true';
  h.tick();
  h.fields.allocated_principal.value = '9000';
  h.change();
  h.tick();
  assert.equal(h.pending.length, 0);
  delete h.form.dataset.rateCheckPending;
  h.form.events['loan-valuation:checked']();
  h.tick();
  assert.equal(h.pending.length, 1);
  assert.equal(h.pending[0].options.body.get('collateral-0-allocated_principal'), '9000');
});
