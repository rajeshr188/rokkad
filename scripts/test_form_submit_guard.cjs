const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const vm = require('node:vm');
const source = readFileSync('static/js/form-submit-guard.js', 'utf8');

function harness({method = 'post', target = '', off = false} = {}) {
  const events = {capture: {}, window: {}};
  const make = (tagName, type = '') => ({tagName, type, disabled: false, dataset: {}, attrs: {},
    getAttribute(name) { return this.attrs[name] ?? null; },
    hasAttribute(name) { return name in this.attrs; },
    setAttribute(name, value) { this.attrs[name] = value; },
    removeAttribute(name) { delete this.attrs[name]; },
    insertAdjacentElement(position, node) { this.retainedAction = node; },
    remove() { this.removed = true; },
  });
  const form = Object.assign(make('FORM'), {method, target, elements: [], children: [],
    matches: selector => selector === 'form', append(node) { this.children.push(node); }});
  form.setAttribute('method', method);
  form.setAttribute('target', target);
  if (off) form.dataset.submitGuard = 'off';
  const submitter = Object.assign(make('BUTTON', 'submit'), {name: 'action', value: 'confirm',
    insertAdjacentElement(position, node) { this.retainedAction = node; }});
  const second = Object.assign(make('BUTTON', 'submit'), {name: 'action', value: 'preview'});
  const alreadyDisabled = Object.assign(make('BUTTON', 'submit'), {disabled: true});
  const file = Object.assign(make('INPUT', 'file'), {files: ['ring.jpg']});
  form.elements.push(submitter, second, alreadyDisabled, file);
  const context = {document: {createElement: tag => make(tag.toUpperCase()),
    addEventListener: (name, fn) => { events.capture[name] = fn; }},
    window: {addEventListener: (name, fn) => { events.window[name] = fn; }}};
  vm.runInNewContext(source, context);
  const event = (options = {}) => ({target: form, submitter, defaultPrevented: false,
    preventDefault() { this.defaultPrevented = true; },
    stopImmediatePropagation() { this.stopped = true; }, ...options});
  function submit(options = {}) {
    const e = event(options);
    events.capture.submit(e);
    if (!e.stopped) events.window.submit(e);
    return e;
  }
  function htmx(options = {}) {
    const xhr = {};
    const e = event({detail: {xhr, elt: {closest: () => form}, requestConfig: {
      verb: 'post', triggeringEvent: {type: 'submit', submitter}, ...options}}});
    events.window['htmx:beforeRequest'](e);
    return e;
  }
  return {form, submitter, second, alreadyDisabled, file, events, submit, htmx,
    reload: () => vm.runInNewContext(source, context)};
}

test('native POST locks once, retains the chosen action and never disables file inputs', () => {
  const h = harness();
  assert.equal(h.submit().defaultPrevented, false);
  assert.equal(h.form.getAttribute('aria-busy'), 'true');
  assert.equal(h.submitter.disabled, true);
  assert.equal(h.second.disabled, true);
  assert.equal(h.file.disabled, false);
  assert.deepEqual(h.file.files, ['ring.jpg']);
  assert.equal(h.submitter.retainedAction.name, 'action');
  assert.equal(h.submitter.retainedAction.value, 'confirm');
  const repeat = h.submit();
  assert.equal(repeat.defaultPrevented, true);
  assert.equal(repeat.stopped, true, 'stop before an HTMX listener can queue a repeat');
  assert.equal(h.form.children.length, 1, 'one pending status');
});

test('prevented preflight/validation/custom-fetch submissions stay editable', () => {
  const h = harness();
  h.submit({defaultPrevented: true});
  assert.equal(h.submitter.disabled, false);
  assert.equal(h.form.children.length, 0);
  assert.equal(h.submitter.retainedAction, undefined);
  h.submit();
  assert.equal(h.submitter.disabled, true, 'a resumed validated submit can acquire the lock');
});

test('GET, alternate windows and dedicated native controllers keep their own behavior', () => {
  for (const options of [{method: 'get'}, {target: '_blank'}, {off: true}]) {
    const h = harness(options);
    h.submit();
    assert.equal(h.submitter.disabled, false);
    assert.equal(h.form.children.length, 0);
  }
});

test('a download button opts out without excluding the other action in its form', () => {
  const h = harness();
  h.submitter.dataset.submitGuard = 'off';
  h.submit();
  assert.equal(h.submitter.disabled, false);
  h.submit({submitter: h.second});
  assert.equal(h.second.disabled, true);
  assert.equal(h.second.retainedAction.value, 'preview');
});

test('effective button method/target and external form association are respected', () => {
  const h = harness();
  h.submitter.attrs.formmethod = 'get';
  h.submit();
  assert.equal(h.submitter.disabled, false);
  delete h.submitter.attrs.formmethod;
  h.submitter.attrs.formtarget = '_blank';
  h.submit();
  assert.equal(h.submitter.disabled, false);
  delete h.submitter.attrs.formtarget;
  h.submitter.attrs.form = 'external-form';
  h.submit();
  assert.equal(h.submitter.retainedAction.getAttribute('form'), 'external-form');
  const other = harness({target: '_blank'});
  other.submitter.attrs.formtarget = '';
  other.form.method = {value: 'a field named method'};
  other.submit();
  assert.equal(other.submitter.disabled, true, 'empty button target means the current window; named fields cannot shadow the method');
});

test('Back restores initial disabled/busy states and removes the temporary action', () => {
  const h = harness();
  h.form.setAttribute('aria-busy', 'false');
  h.submit();
  const action = h.submitter.retainedAction;
  const status = h.form.children[0];
  h.events.window.pageshow();
  assert.equal(h.submitter.disabled, false);
  assert.equal(h.alreadyDisabled.disabled, true);
  assert.equal(h.form.getAttribute('aria-busy'), 'false');
  assert.equal(action.removed, true);
  assert.equal(status.removed, true);
  assert.equal(h.submit().defaultPrevented, false);
});

test('keyboard submit without a submitter does not invent an action', () => {
  const h = harness();
  h.submit({submitter: null});
  assert.equal(h.submitter.disabled, true);
  assert.equal(h.submitter.retainedAction, undefined);
});

test('HTMX locks after serialization, rejects repeats and restores after a response', () => {
  const h = harness();
  const first = h.htmx();
  assert.equal(h.submitter.disabled, true);
  assert.equal(h.submitter.retainedAction, undefined, 'no duplicate serialized action');
  assert.equal(h.htmx().defaultPrevented, true);
  assert.equal(h.submit().stopped, true);
  h.events.window['htmx:afterRequest']({detail: {xhr: first.detail.xhr}});
  assert.equal(h.submitter.disabled, false);
  assert.equal(h.alreadyDisabled.disabled, true);
  assert.equal(h.form.getAttribute('aria-busy'), null);
  assert.equal(h.htmx().defaultPrevented, false);
});

test('unrelated HTMX replies cannot unlock another request', () => {
  const h = harness();
  h.htmx();
  h.events.window['htmx:afterRequest']({detail: {xhr: {}}});
  assert.equal(h.submitter.disabled, true);
});

test('background HTMX calculations, selection previews and reads do not lock saves', () => {
  for (const options of [{verb: 'get'}, {triggeringEvent: {type: 'change'}}, {triggeringEvent: undefined}]) {
    const h = harness();
    h.htmx(options);
    assert.equal(h.submitter.disabled, false);
  }
});

test('a dedicated controller explicitly retains its submission ownership', () => {
  const h = harness({off: true});
  h.htmx();
  assert.equal(h.submitter.disabled, false);
});

test('executing a swapped copy of the shared script does not replace a live guard', () => {
  const h = harness();
  h.submit();
  h.reload();
  assert.equal(h.submit().stopped, true);
  h.events.window.pageshow();
  assert.equal(h.submitter.disabled, false);
});
