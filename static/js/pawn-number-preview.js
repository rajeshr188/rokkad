function initPawnNumberPreview() {
  const series = document.getElementById('id_series');
  const output = document.getElementById('expected-loan-number');
  const data = document.getElementById('loan-number-previews');
  if (!series || !output || !data || output.dataset.previewReady) return;
  output.dataset.previewReady = 'true';
  const previews = JSON.parse(data.textContent);
  const lanes = document.querySelector('[data-numbering-lanes]');
  const lane = document.getElementById('id_numbering_lane');
  const earlier = document.getElementById('id_earlier_loan_number');
  const date = document.getElementById('id_loan_date');
  function updateLane(suggest) {
    if (!lanes || !lane || !earlier || !date) return;
    const preview = previews[series.value];
    const available = Boolean(preview?.earlier_number);
    lane.querySelector('[value="earlier"]').disabled = !available;
    if (!available) lane.value = 'live';
    const active = lane.value === 'earlier';
    earlier.closest('[data-earlier-number]').hidden = !active;
    earlier.disabled = !active;
    if (!suggest) {
      if (active && !earlier.value) earlier.value = preview.earlier_number;
      return;
    }
    earlier.value = active ? preview.earlier_number : '';
    date.value = active ? preview.earlier_date : lanes.dataset.liveDate;
    date.dispatchEvent(new Event('change', { bubbles: true }));
  }
  function update() {
    const preview = Object.prototype.hasOwnProperty.call(previews, series.value)
      ? previews[series.value] : null;
    output.textContent = preview
      ? (preview.value || preview.error || output.dataset.unavailableMessage)
      : output.dataset.selectMessage;
    output.classList.toggle('text-danger', Boolean(preview && !preview.value));
    output.classList.toggle('font-monospace', Boolean(preview && preview.value));
  }
  function onSeriesChange() {
    update();
    updateLane(lane?.value === 'earlier');
  }
  series.addEventListener('change', onSeriesChange);
  lane?.addEventListener('change', () => updateLane(true));
  // Select2 emits its selection changes through jQuery on enhanced selects.
  if (window.jQuery) window.jQuery(series).on('change', (event) => {
    if (!event.originalEvent) onSeriesChange();
  });
  window.addEventListener('pageshow', update);
  update();
  updateLane(false);
}
document.addEventListener("DOMContentLoaded", initPawnNumberPreview);
document.addEventListener("loan-entry:ready", initPawnNumberPreview);
