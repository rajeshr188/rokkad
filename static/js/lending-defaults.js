document.addEventListener('DOMContentLoaded', () => {
  const form = document.querySelector('[data-lending-defaults]');
  if (!form) return;

  const field = name => form.elements.namedItem(name);
  const resetButtons = form.querySelectorAll('[data-reset-default]');
  const resetField = button => field(button.closest('[data-default-field]').dataset.defaultField);
  const unsetTenure = field('no_standard_tenure');
  const hasErrors = form.querySelector('[data-form-errors]');
  const applicability = {
    partial_month_cutoff_days: ['partial_month_method', form.dataset.parentPartialMonthMethod, 'SLAB'],
    partial_month_lower_fraction: ['partial_month_method', form.dataset.parentPartialMonthMethod, 'SLAB'],
    capitalization_interval_periods: ['interest_method', form.dataset.parentInterestMethod, 'COMPOUND'],
  };
  const missingWorkspaceValues = new Set(
    resetButtons.length ? [] : Object.keys(applicability).filter(name => field(name).value === '')
  );

  const update = () => {
    resetButtons.forEach(button => {
      const input = resetField(button);
      button.hidden = input.value === '' &&
        !(input.name === 'default_tenure_months' && unsetTenure?.checked);
    });
    if (hasErrors) return;
    Object.entries(applicability).forEach(([name, [methodName, parentMethod, applicableMethod]]) => {
      const input = field(name);
      const method = field(methodName).value || parentMethod;
      const wrapper = input.closest('[data-default-field]');
      // Dormant settings are still submitted, including explicit zero values.
      wrapper.hidden = Boolean(method && method !== applicableMethod && !missingWorkspaceValues.has(name) && input.validity.valid);
    });
  };

  resetButtons.forEach(button => button.addEventListener('click', () => {
    const input = resetField(button);
    input.value = '';
    if (input.name === 'default_tenure_months' && unsetTenure) unsetTenure.checked = false;
    input.focus();
    update();
  }));
  form.addEventListener('input', update);
  form.addEventListener('change', update);
  form.addEventListener('invalid', event => {
    const section = event.target.closest('details');
    if (section) section.open = true;
  }, true);
  update();
});
