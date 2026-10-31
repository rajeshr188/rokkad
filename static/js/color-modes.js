/* Browser appearance preference. Load before styles so the first paint is correct. */
(() => {
  'use strict';
  const root = document.documentElement;
  const system = window.matchMedia('(prefers-color-scheme: dark)');
  const valid = value => ['light', 'dark', 'auto'].includes(value);
  const icons = {light: 'sun', dark: 'moon-stars', auto: 'circle-half'};
  let preference = 'auto';
  try {
    const stored = window.localStorage.getItem('theme');
    if (valid(stored)) preference = stored;
  } catch (_) { /* Appearance still works when browser storage is unavailable. */ }

  const updateControls = () => {
    document.querySelectorAll('[data-color-mode-switcher]').forEach(control => {
      const selected = control.querySelector(`[data-bs-theme-value="${preference}"]`);
      if (!selected) return;
      control.hidden = false;
      control.querySelectorAll('[data-bs-theme-value]').forEach(button => {
        const active = button === selected;
        button.classList.toggle('active', active);
        button.setAttribute('aria-pressed', String(active));
      });
      const icon = control.querySelector('[data-color-mode-icon]');
      if (icon) icon.className = `bi bi-${icons[preference]}`;
      const label = control.querySelector('[data-color-mode-label]');
      if (label) label.textContent = selected.textContent.trim();
    });
  };
  const apply = () => {
    const resolved = preference === 'auto' ? (system.matches ? 'dark' : 'light') : preference;
    root.setAttribute('data-bs-theme', resolved);
    root.setAttribute('data-color-mode', preference);
    updateControls();
  };
  apply();
  system.addEventListener('change', () => {
    if (preference === 'auto') apply();
  });
  window.addEventListener('storage', event => {
    let local;
    try { local = window.localStorage; } catch (_) { return; }
    if (event.storageArea !== local || (event.key !== 'theme' && event.key !== null)) return;
    preference = valid(event.newValue) ? event.newValue : 'auto';
    apply();
  });
  document.addEventListener('DOMContentLoaded', () => {
    updateControls();
    document.querySelectorAll('[data-color-mode-switcher] [data-bs-theme-value]').forEach(button => {
      button.addEventListener('click', () => {
        const value = button.getAttribute('data-bs-theme-value');
        if (!valid(value)) return;
        preference = value;
        try { window.localStorage.setItem('theme', preference); } catch (_) { /* Optional storage. */ }
        apply();
        const toggle = button.closest('[data-color-mode-switcher]').querySelector('[data-bs-toggle="dropdown"]');
        if (toggle) toggle.focus();
      });
    });
  });
})();
