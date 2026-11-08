const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const crypto = require('node:crypto');
const path = require('node:path');

function fixture({stored = null, dark = false, blocked = false, controls = true} = {}) {
  const events = {}, attributes = {}, writes = [];
  const system = {matches: dark, addEventListener: (name, fn) => { events.system = fn; }};
  const storage = {
    getItem() { if (blocked) throw Error('storage denied'); return stored; },
    setItem(key, value) { if (blocked) throw Error('storage denied'); writes.push([key, value]); },
  };
  const icon = {}, label = {}, toggle = {focus() { toggle.focused = true; }};
  const buttons = ['light', 'dark', 'auto'].map(value => ({
    value, textContent: {light: 'Light', dark: 'Dark', auto: 'System'}[value], attributes: {},
    classList: {toggle(name, active) { this[name] = active; }},
    setAttribute(key, value) { this.attributes[key] = value; },
    getAttribute() { return this.value; },
    addEventListener(name, handler) { this.click = handler; },
    closest() { return control; },
  }));
  const control = {hidden: true,
    querySelectorAll: () => buttons,
    querySelector(selector) {
      if (selector === '[data-color-mode-icon]') return icon;
      if (selector === '[data-color-mode-label]') return label;
      if (selector === '[data-bs-toggle="dropdown"]') return toggle;
      return buttons.find(b => selector.includes(`"${b.value}"`));
    },
  };
  const document = {
    documentElement: {setAttribute: (key, value) => { attributes[key] = value; }},
    querySelectorAll: selector => !controls ? [] : selector.includes(' [') ? buttons : [control],
    addEventListener: (name, fn) => { events[name] = fn; },
  };
  const window = {localStorage: storage, matchMedia: () => system,
    addEventListener: (name, fn) => { events[name] = fn; }};
  vm.runInNewContext(fs.readFileSync('static/js/color-modes.js', 'utf8'), {document, window});
  return {attributes, events, system, buttons, control, label, icon, toggle, storage, writes,
    ready: () => events.DOMContentLoaded(),
    os(dark) { system.matches = dark; events.system(); },
    stored(value, key = 'theme', storageArea = storage) { events.storage({key, newValue: value, storageArea}); },
    choose(value) { buttons.find(b => b.value === value).click(); },
  };
}

test('system preference resolves before DOM ready; its label and pressed state remain System', () => {
  const f = fixture({dark: true});
  assert.equal(f.attributes['data-bs-theme'], 'dark');
  assert.equal(f.attributes['data-color-mode'], 'auto');
  f.ready();
  assert.equal(f.label.textContent, 'System');
  assert.equal(f.buttons[2].attributes['aria-pressed'], 'true');
  assert.equal(f.control.hidden, false);
  f.os(false);
  assert.equal(f.attributes['data-bs-theme'], 'light');
});

test('saved manual choice overrides OS; choosing System resumes OS updates', () => {
  const f = fixture({stored: 'light', dark: true}); f.ready();
  assert.equal(f.attributes['data-bs-theme'], 'light');
  f.os(false); f.os(true);
  assert.equal(f.attributes['data-bs-theme'], 'light');
  f.choose('dark');
  assert.deepEqual(f.writes, [['theme', 'dark']]);
  assert.equal(f.icon.className, 'bi bi-moon-stars');
  assert.equal(f.label.textContent, 'Dark');
  assert.equal(f.buttons.filter(b => b.attributes['aria-pressed'] === 'true').length, 1);
  assert.equal(f.toggle.focused, true);
  f.choose('auto'); f.os(false);
  assert.equal(f.attributes['data-bs-theme'], 'light');
});

test('invalid saved values fall back to System without becoming selectors or attributes', () => {
  for (const stored of ['', 'sepia', '"][onclick="bad', 'DARK']) {
    const f = fixture({stored, dark: true}); f.ready();
    assert.equal(f.attributes['data-bs-theme'], 'dark');
    assert.equal(f.attributes['data-color-mode'], 'auto');
  }
});

test('denied storage still allows a manual choice for this page and ignores OS changes', () => {
  const f = fixture({blocked: true}); f.ready(); f.choose('dark'); f.os(false);
  assert.equal(f.attributes['data-bs-theme'], 'dark');
  assert.equal(f.label.textContent, 'Dark');
});

test('another tab updates the preference; clearing it resumes System; unrelated storage is ignored', () => {
  const f = fixture(); f.ready();
  f.stored('dark'); assert.equal(f.attributes['data-bs-theme'], 'dark');
  f.stored('light', 'unrelated-preference'); assert.equal(f.attributes['data-bs-theme'], 'dark');
  f.stored('light', 'theme', {}); assert.equal(f.attributes['data-bs-theme'], 'dark');
  f.stored(null, null); assert.equal(f.attributes['data-color-mode'], 'auto');
  f.os(true); assert.equal(f.attributes['data-bs-theme'], 'dark');
});

test('pages without a switcher still resolve their appearance safely', () => {
  const f = fixture({controls: false, stored: 'dark'}); f.ready();
  assert.equal(f.attributes['data-bs-theme'], 'dark');
});

test('vendored icon assets match their pinned checksums and cover app template glyphs', () => {
  const dir = 'static/vendor/bootstrap-icons-1.13.2';
  const manifest = JSON.parse(fs.readFileSync(`${dir}/manifest.json`, 'utf8'));
  for (const [name, entry] of Object.entries(manifest.assets)) {
    assert.equal(crypto.createHash('sha256').update(fs.readFileSync(`${dir}/${name}`)).digest('hex'), entry.sha256, name);
  }
  const css = fs.readFileSync(`${dir}/bootstrap-icons.css`, 'utf8');
  function walk(dir) {
    return fs.readdirSync(dir, {withFileTypes: true}).flatMap(f => f.isDirectory() ? walk(path.join(dir, f.name)) : [path.join(dir, f.name)]);
  }
  for (const file of walk('templates').filter(f => f.endsWith('.html') && !f.endsWith('_base.html'))) {
    const html = fs.readFileSync(file, 'utf8');
    for (const match of html.matchAll(/\bbi-([a-z0-9-]+)\b/g)) {
      assert.ok(css.includes(`.bi-${match[1]}::before`), `${file}: missing ${match[0]}`);
    }
    assert.ok(!/\bfa[srlb]? fa-/.test(html), `${file}: obsolete Font Awesome dependency`);
  }
});
