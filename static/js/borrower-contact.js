(() => {
  const dialog = document.getElementById("contact-dialog");
  const body = document.getElementById("contact-body");
  if (!dialog || !body) return;
  let changed = false;
  dialog.addEventListener("click", e => { if (e.target.closest("[data-later]")) { e.preventDefault(); dialog.close(); } });
  dialog.addEventListener("close", () => {
    body.replaceChildren();
    if (changed) location.reload();
  });
  document.addEventListener("htmx:beforeSwap", e => {
    if (e.detail.target === body && e.detail.xhr.getResponseHeader("X-Rokkad-Fragment") !== body.id) {
      e.detail.shouldSwap = false;
      body.textContent = "Contact unavailable. Refresh the page and check your access.";
      dialog.showModal();
    }
  });
  document.addEventListener("htmx:afterSwap", e => {
    if (e.detail.target !== body) return;
    if (!dialog.open) dialog.showModal();
    dialog.scrollTop = 0;
    body.querySelector("[data-contact-title]")?.focus({preventScroll:true});
    const link = body.querySelector("[data-handover]");
    if (link || body.querySelector("[data-contact-saved]")) changed = true;
    if (link) {
      const url = new URL(link.href);
      if (url.protocol === "tel:" || url.origin === "https://wa.me") link.click();
    }
  });
  document.addEventListener("change", e => {
    if (e.target.matches("[data-contact-channel]")) {
      const missed = e.target.form.querySelector('option[value="missed"]');
      missed.disabled = e.target.value === "visit";
      if (missed.disabled && missed.selected) e.target.form.elements.outcome.value = "spoke";
    }
  });
})();
