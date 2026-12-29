const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const vm = require('node:vm');
const source = ['search-feedback.js', 'loan-directory.js']
  .map(file => readFileSync('static/js/' + file, 'utf8')).join('\n');

function harness(prefix = 'loan') {
  const listeners = {}, nodes = {}, redirects = [];
  const node = id => nodes[id] = {
    id, attrs: {}, hidden: true, textContent: '', focused: false,
    setAttribute(key, value) { this.attrs[key] = value; },
    removeAttribute(key) { delete this.attrs[key]; },
    focus() { this.focused = true; },
  };
  const results = node(prefix + '-results'), heading = node(prefix + '-results-title');
  results.dataset = {searchFeedback: prefix};
  results.hasAttribute = key => key === 'data-focus-on-submit' && prefix === 'loan';
  heading.textContent = '3 loans found';
  node(prefix + '-search-error'); node(prefix + '-search-announcement');
  const next = {value: ''};
  node('navbar-language').closest = () => ({querySelector: () => next});
  const window = {location: {origin: 'https://example.test', href: 'https://example.test/loans/', pathname: '/loans/', search: '?q=test', assign: url => redirects.push(url)}};
  window.addEventListener = (name, fn) => {listeners[name] = fn;};
  const caption = {textContent: ''};
  const sort = {
    selectedOptions: [{textContent: ' Latest first '}],
    matches: selector => selector === '.list-order select',
    closest: selector => selector === '.loan-directory, .party-directory' && {
      querySelector: key => key === '.list-caption' ? caption : null,
    },
  };
  const querySelectorAll = selector => sort.matches(selector) ? [sort] : [];
  vm.runInNewContext(source, {window, location: window.location, URL, document: {querySelectorAll, getElementById: id => nodes[id], addEventListener: (name, fn) => {listeners[name] = fn;}}});
  const emit = (name, detail = {}) => {
    const event = {detail: {target: results, ...detail}};
    listeners[name](event);
    return event.detail;
  };
  return {nodes, results, heading, next, redirects, emit, listeners, sort, caption};
}

test('typing keeps focus; explicit paging focuses the results and announces updates', () => {
  const h = harness();
  h.emit('htmx:beforeRequest', {elt: {hasAttribute: () => false}});
  assert.equal(h.results.attrs['aria-busy'], 'true');
  h.emit('htmx:afterSwap');
  assert.equal(h.heading.focused, false);
  assert.equal(h.nodes['loan-search-announcement'].textContent, '3 loans found');
  assert.equal(h.next.value, '/loans/?q=test');
  h.emit('htmx:beforeRequest', {elt: {hasAttribute: () => true}});
  h.emit('htmx:afterSwap');
  assert.equal(h.heading.focused, true);
  assert.equal(h.results.attrs['aria-busy'], undefined);
});

test('expired sessions navigate normally; external redirects never navigate', () => {
  const h = harness();
  const response = responseURL => ({status: 200, responseURL, getResponseHeader: () => null});
  const detail = h.emit('htmx:beforeSwap', {xhr: response('https://example.test/login/')});
  assert.equal(detail.shouldSwap, false);
  assert.deepEqual(h.redirects, ['https://example.test/login/']);
  assert.equal(h.emit('htmx:beforeSwap', {xhr: response('https://other.test/login/')}).shouldSwap, false);
  assert.equal(h.redirects.length, 1);
  assert.equal(h.emit('htmx:beforeSwap', {xhr: {status: 200, getResponseHeader: () => 'loan-results'}}).shouldSwap, undefined);
});

test('failed searches show recovery and subsequent attempts clear the warning', () => {
  const h = harness();
  h.emit('htmx:beforeRequest');
  h.emit('htmx:afterRequest', {failed: true});
  assert.equal(h.nodes['loan-search-error'].hidden, false);
  assert.equal(h.results.attrs['aria-busy'], undefined);
  h.emit('htmx:beforeRequest');
  assert.equal(h.nodes['loan-search-error'].hidden, true);
});

test('both directories announce swaps and keep their existing submit focus behavior', () => {
  for (const prefix of ['loan', 'party']) {
    const h = harness(prefix);
    h.emit('htmx:beforeRequest', {triggeringEvent: {type: 'submit'}});
    h.emit('htmx:afterSwap');
    assert.equal(h.heading.focused, prefix === 'loan');
    assert.equal(h.nodes[prefix + '-search-announcement'].textContent, '3 loans found');
  }
});

test('linked filter errors open the collapsed filter and focus its control', () => {
  const h = harness(), disclosure = {open: false};
  const field = h.nodes.id_loan_date_to = {closest: () => disclosure, focus() {this.focused = true;}};
  let prevented = false;
  h.listeners.click({target: {closest: () => ({hash: '#id_loan_date_to'})}, preventDefault() {prevented = true;}});
  assert.equal(prevented, true);
  assert.equal(disclosure.open, true);
  assert.equal(field.focused, true);
});

test('both directory captions reflect the initial and changed sort order', () => {
  for (const prefix of ['loan', 'party']) {
    const {sort, caption, listeners} = harness(prefix);
    assert.equal(caption.textContent, 'Latest first');
    sort.selectedOptions = [{textContent: 'Oldest first'}];
    listeners.change({target: sort});
    assert.equal(caption.textContent, 'Oldest first');
  }
});
