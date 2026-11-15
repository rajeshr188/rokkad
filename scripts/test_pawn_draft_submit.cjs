// Browser submit contract, including the price-preflight event ordering.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const vm = require('node:vm');
const source = readFileSync('static/js/pawn-draft-submit.js', 'utf8');

function harness(withReview = false, existingDraft = false, withCompletion = false, withRecording = false) {
  const status = {hidden: true, textContent: ''};
  const save = {name: 'action', value: 'save', textContent: 'Save draft', disabled: false};
  const preview = {name: 'action', value: 'preview', textContent: 'Preview economics', disabled: false};
  const review = {name: 'action', value: 'review', textContent: 'Review loan', disabled: false};
  const complete = {name: 'action', value: 'complete', textContent: 'Save, approve and record payout', disabled: false};
  const record = {name: 'action', value: 'record', textContent: 'Record loan', disabled: false};
  const buttons = withRecording ? [record, save, preview]
    : withCompletion ? [complete, ...(withReview ? [review] : []), save, preview]
    : withReview ? [review, save, preview] : [save, preview];
  const fields = [{name: 'borrower', value: '4'}, {name: 'submission_token', value: 'same-form-reference'},
    {name: 'photograph', files: ['camera-photo.jpg']}];
  const form = {
    dataset: {}, attrs: {}, fields, buttons,
    querySelector: selector => selector === '[name=submission_token]' ? (existingDraft ? null : fields[1]) : status, querySelectorAll: () => buttons,
    addEventListener(name, callback) { this[name] = callback; },
    append(input) { fields.push(input); input.remove = () => fields.splice(fields.indexOf(input), 1); },
    setAttribute(name, value) { this.attrs[name] = value; }, removeAttribute(name) { delete this.attrs[name]; },
  };
  const document = {querySelector: () => form, createElement: () => ({}),
    addEventListener(name, callback) { this[name] = callback; }};
  const window = {addEventListener(name, callback) { this[name] = callback; }};
  vm.runInNewContext(source, {document, window});
  document.DOMContentLoaded();
  function submit(submitter = save, prevented = false) {
    const event = {submitter, defaultPrevented: prevented, preventDefault() { this.defaultPrevented = true; }};
    form.submit(event);
    return event;
  }
  return {form, status, save, preview, review, complete, record, window, submit};
}

test('Record loan preserves its action, identity and photo through submit, repeat and Back', () => {
  const h = harness(false, false, false, true);
  h.submit(h.record);
  assert.equal(h.form.fields.find(row => row.name === 'action').value, 'record');
  assert.match(h.status.textContent, /Recording the agreement and its dated payout/);
  assert.equal(h.record.disabled, true);
  assert.equal(h.save.disabled, true);
  assert.equal(h.form.fields.find(row => row.name === 'submission_token').value, 'same-form-reference');
  assert.deepEqual(h.form.fields.find(row => row.name === 'photograph').files, ['camera-photo.jpg']);
  assert.equal(h.submit(h.record).defaultPrevented, true);
  assert.equal(h.form.fields.filter(row => row.name === 'action').length, 1);
  h.window.pageshow({persisted: true});
  assert.equal(h.record.disabled, false);
  assert.equal(h.record.textContent, 'Record loan');
  assert.equal(h.form.fields.find(row => row.name === 'action'), undefined);
  h.submit(null);
  assert.equal(h.form.fields.find(row => row.name === 'action').value, 'record');
});

test('saving locks buttons and preserves action, identity and photograph input', () => {
  const h = harness();
  assert.equal(h.submit().defaultPrevented, false);
  assert.equal(h.save.disabled, true);
  assert.equal(h.preview.disabled, true);
  assert.equal(h.save.textContent, 'Saving…');
  assert.equal(h.status.hidden, false);
  assert.match(h.status.textContent, /draft is saved/);
  assert.equal(h.form.fields.find(row => row.name === 'action').value, 'save');
  assert.equal(h.form.fields.find(row => row.name === 'submission_token').value, 'same-form-reference');
  assert.deepEqual(h.form.fields.find(row => row.name === 'photograph').files, ['camera-photo.jpg']);
  assert.equal(h.submit().defaultPrevented, true);
  assert.equal(h.submit(null).defaultPrevented, true);
  assert.equal(h.form.fields.filter(row => row.name === 'action').length, 1);
});

test('one-step completion locks repeat submits and announces the payout action', () => {
  const h = harness(false, false, true);
  h.submit(h.complete);
  assert.equal(h.complete.disabled, true);
  assert.equal(h.save.disabled, true);
  assert.equal(h.complete.textContent, 'Completing loan…');
  assert.match(h.status.textContent, /agreement, approval and confirmed payout together/);
  assert.equal(h.form.fields.find(row => row.name === 'action').value, 'complete');
  assert.equal(h.submit(h.complete).defaultPrevented, true);
  assert.equal(h.form.fields.filter(row => row.name === 'action').length, 1);
});

test('prevented price-check event remains editable, resumed preview keeps preview action', () => {
  const h = harness();
  h.submit(h.preview, true);
  assert.equal(h.save.disabled, false);
  assert.equal(h.form.dataset.draftSubmitting, undefined);
  assert.equal(h.form.fields.find(row => row.name === 'action'), undefined);
  h.submit(h.preview);
  assert.equal(h.form.fields.find(row => row.name === 'action').value, 'preview');
  assert.equal(h.preview.textContent, 'Preparing preview…');
  assert.match(h.status.textContent, /Checking does not save changes/);
});

test('Back after failed navigation restores controls with the original submission identity', () => {
  const h = harness();
  h.submit();
  h.window.pageshow({persisted: true});
  assert.equal(h.save.disabled, false);
  assert.equal(h.preview.disabled, false);
  assert.equal(h.save.textContent, 'Save draft');
  assert.equal(h.status.hidden, true);
  assert.equal(h.form.fields.find(row => row.name === 'action'), undefined);
  assert.equal(h.form.fields.find(row => row.name === 'submission_token').value, 'same-form-reference');
  assert.equal(h.submit().defaultPrevented, false);
});

test('keyboard submission defaults to save without needing a clicked button', () => {
  const h = harness();
  h.submit(null);
  assert.equal(h.form.fields.find(row => row.name === 'action').value, 'save');
  assert.equal(h.save.textContent, 'Saving…');
});

test('SIMPLE review survives preflight and keyboard submit; Save draft stays distinct', () => {
  const h = harness(true);
  h.submit(h.review, true);
  assert.equal(h.review.disabled, false);
  h.submit(h.review);
  assert.equal(h.form.fields.find(row => row.name === 'action').value, 'review');
  assert.equal(h.review.textContent, 'Preparing review…');
  assert.equal(h.save.disabled, true);
  h.window.pageshow({persisted: true});
  h.submit(null);
  assert.equal(h.form.fields.find(row => row.name === 'action').value, 'review');
  h.window.pageshow({persisted: true});
  h.submit(h.save);
  assert.equal(h.form.fields.find(row => row.name === 'action').value, 'save');
});

test('editing preserves the review action and describes saving the same draft', () => {
  const h = harness(true, true);
  h.submit(h.review);
  assert.equal(h.form.fields.find(row => row.name === 'action').value, 'review');
  assert.match(h.status.textContent, /changes to this draft are saved/);
  h.window.pageshow({persisted: true});
  h.submit(h.preview);
  assert.match(h.status.textContent, /Checking does not save changes/);
});
