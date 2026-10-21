const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

function fixture() {
  const listeners = {};
  const errors = { hidden: true };
  const attributes = { 'aria-busy': 'false', 'hx-get': '/w/review/?view=risk&section=health' };
  const section = { id: 'dashboard-health', setAttribute: (k, v) => { attributes[k] = v; }, getAttribute: k => attributes[k] };
  const calls = [];
  let reloads = 0;
  const window = {
    location: { href: 'https://review.test/w/review/?view=risk', origin: 'https://review.test', pathname: '/w/review/', reload: () => { reloads++; } },
    htmx: { ajax: (...args) => { calls.push(args); return Promise.resolve(); } },
    addEventListener: (name, handler) => { listeners[name] = handler; },
  };
  const document = {
    querySelectorAll: () => [section],
    getElementById: id => id === section.id ? section : errors,
    addEventListener: (name, handler) => { listeners[name] = handler; },
  };
  vm.runInNewContext(fs.readFileSync('static/js/workspace-dashboard.js', 'utf8'), { window, document, URL });
  const event = (marker = 'dashboard-health', changes = {}) => ({ detail: { target: section, shouldSwap: true, failed: false,
    xhr: { status: 200, responseURL: window.location.href, getResponseHeader: () => marker }, ...changes } });
  return { listeners, section, errors, calls, attributes, event, reloads: () => reloads };
}

test('valid selected-view fragments finish loading without a retry message', () => {
  const f = fixture();
  f.listeners['htmx:beforeRequest'](f.event());
  assert.equal(f.attributes['aria-busy'], 'true');
  f.listeners['htmx:afterRequest'](f.event());
  assert.equal(f.attributes['aria-busy'], 'false');
  assert.equal(f.errors.hidden, true);
});

test('a successful full HTML/login response cannot replace a dashboard fragment', () => {
  const f = fixture();
  const event = f.event(null);
  f.listeners['htmx:beforeSwap'](event);
  assert.equal(event.detail.shouldSwap, false);
  f.listeners['htmx:afterRequest'](event);
  assert.equal(f.errors.hidden, false);
});

test('wrong-view fragments are rejected even with a 200 response', () => {
  const f = fixture();
  const event = f.event('dashboard-overview');
  f.listeners['htmx:beforeSwap'](event);
  assert.equal(event.detail.shouldSwap, false);
});

test('failed loads offer retry and cannot issue a second in-flight request', () => {
  const f = fixture();
  f.listeners['htmx:afterRequest'](f.event(null, { failed: true }));
  assert.equal(f.errors.hidden, false);
  const click = { target: { closest: () => ({ dataset: { dashboardRetry: 'dashboard-health' } }) } };
  f.listeners.click(click);
  assert.equal(f.calls.length, 1);
  assert.equal(f.calls[0][1], '/w/review/?view=risk&section=health');
  f.listeners['htmx:beforeRequest'](f.event());
  f.listeners.click(click);
  assert.equal(f.calls.length, 1);
});

test('billing/login redirects reload ordinary navigation and bfcache restores revalidate', () => {
  const f = fixture();
  const event = f.event(null);
  event.detail.xhr.responseURL = 'https://review.test/accounts/login/';
  f.listeners['htmx:beforeSwap'](event);
  assert.equal(f.reloads(), 1);
  f.listeners.pageshow({ persisted: true });
  assert.equal(f.reloads(), 2);
});
