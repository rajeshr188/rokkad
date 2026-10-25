(() => {
  'use strict';
  const button = document.getElementById('copy-pairing-message');
  const message = document.getElementById('rokkad-pairing-message');
  const status = document.getElementById('pairing-copy-status');
  if (!button || !message || !status) return;
  button.hidden = false;
  button.addEventListener('click', async () => {
    button.disabled = true;
    try {
      await navigator.clipboard.writeText(message.textContent.trim());
      status.textContent = status.dataset.copied;
    } catch {
      status.textContent = status.dataset.failed;
    } finally {
      button.disabled = false;
    }
  });
})();
