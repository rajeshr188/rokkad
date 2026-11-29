/* Labels describe the existing fields; no financial values are calculated here. */
function initDirectEntryLayout() {
  const root = document.querySelector('[data-new-loan-entry]');
  if (!root || !root.querySelector('[data-draft-save-form]') || root.dataset.directLabelsReady) return;
  root.dataset.directLabelsReady = 'true';
  const update = () => {
    const tenure = root.querySelector('[name=tenure_months]');
    const tenureLabel = root.querySelector('[data-direct-tenure-label]');
    if (tenureLabel && tenure) tenureLabel.textContent = tenure.value || 'Enter tenure';
  };
  root.addEventListener('input', update);
  root.addEventListener('change', update);
  update();
}
document.addEventListener('DOMContentLoaded', initDirectEntryLayout);
document.addEventListener('loan-entry:ready', initDirectEntryLayout);
