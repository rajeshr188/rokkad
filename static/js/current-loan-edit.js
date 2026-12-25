"use strict";

const loanEditForm = document.querySelector("[data-current-loan-edit]");

if (loanEditForm) {
    const rows = [];
    const container = loanEditForm.querySelector("#collateral-formset");
    const add = loanEditForm.querySelector("#add-collateral");
    const article = row => ({
        row,
        amount: row.querySelector('[name$="-allocated_principal"]'),
        rate: row.querySelector('[name$="-monthly_interest_rate"]'),
        metal: row.querySelector('[name$="-metal"]'),
        suggestion: row.querySelector("[data-rate-suggestion]"),
        applyRate: row.querySelector("[data-apply-rate]"),
    });
    const currency = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" });
    const percent = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 6 });
    const fields = loanEditForm.elements;
    const originalPrincipal = Number(loanEditForm.dataset.originalPrincipal);
    const originalOutstanding = Number(loanEditForm.dataset.originalOutstanding);
    const originalRate = Number(loanEditForm.dataset.originalRate);
    const summary = loanEditForm.querySelector("[data-edit-summary]");

    function number(value) {
        return value === "" ? null : Number(value);
    }

    function compare(previous, proposed, format) {
        if (proposed === null) return "Unavailable";
        const previousText = format(previous);
        const proposedText = format(proposed);
        return previousText === proposedText ? proposedText : previousText + " → " + proposedText;
    }

    function refreshAmounts() {
        const adding = rows.some(({row}) => row.hasAttribute("data-new-article"));
        loanEditForm.querySelector("[data-addition-note]").hidden = !adding;
        fields.reason.required = adding;
        const reasonLabel = fields.reason.labels[0];
        if (reasonLabel) reasonLabel.textContent = adding ? "Edit note (required for added articles)" : "Edit note (optional)";
        const changed = adding || rows.some(({ row, amount, rate }) =>
            number(row.dataset.originalAmount) !== number(amount.value)
            || number(row.dataset.originalRate) !== number(rate.value)
        );
        const complete = rows.every(({ amount, rate }) =>
            amount.value !== "" && rate.value !== "" && amount.validity.valid && rate.validity.valid
        );
        const sum = rows.reduce((total, { amount }) => total + Number(amount.value), 0);
        const monthly = rows.reduce((total, { amount, rate }) =>
            total + Number(amount.value) * Number(rate.value) / 100, 0
        );
        const principal = !changed ? originalPrincipal : complete && sum > 0 ? sum : null;
        const rate = !changed ? originalRate : principal === null ? null : monthly * 100 / sum;
        const adjusted = principal === null ? null : originalOutstanding + principal - originalPrincipal;
        const outstanding = adjusted === null || adjusted < 0 ? null : adjusted;
        fields.principal_amount.value = principal === null ? "" : principal.toFixed(2);
        if (fields.use_suggested_principal.checked && outstanding !== null) {
            fields.principal_outstanding.value = outstanding.toFixed(2);
        }
        summary.querySelector('[data-summary="principal"]').textContent =
            compare(originalPrincipal, principal, currency.format);
        summary.querySelector('[data-summary="rate"]').textContent =
            compare(originalRate, rate, value => percent.format(value) + "%");
        summary.querySelector('[data-summary="outstanding"]').textContent =
            compare(originalOutstanding, outstanding, currency.format);
        const values = rows.map(({row}) => Number(row.querySelector('[name$="-appraised_value"]').value));
        const totalValue = values.reduce((a, b) => a + b, 0);
        const due = number(fields.principal_outstanding.value);
        summary.querySelector('[data-summary="ltv"]').textContent =
            due !== null && totalValue > 0 && values.every(value => value > 0)
                ? percent.format(due * 100 / totalValue) + "%" : "Appraisal incomplete";
        const originalMonthly = originalPrincipal * originalRate / 100;
        summary.querySelector('[data-summary="monthly"]').textContent =
            compare(originalMonthly, !changed ? originalMonthly : rate === null ? null : monthly, currency.format);
    }

    async function refreshRate({ row, rate, metal, suggestion, applyRate }) {
        const selectedMetal = metal.value;
        const loanDate = fields.loan_date.value;
        suggestion.textContent = "";
        applyRate.hidden = true;
        if (!loanDate || !selectedMetal || selectedMetal === row.dataset.originalMetal) return;

        const url = new URL(loanEditForm.action);
        url.search = new URLSearchParams({ rate_for: selectedMetal, loan_date: loanDate });
        suggestion.textContent = "Checking the rate for this metal and loan date…";
        let suggestedRate = null;
        try {
            const response = await fetch(url, { headers: { Accept: "application/json" } });
            if (response.ok) suggestedRate = (await response.json()).rate;
        } catch {
            // Staff can still enter the agreed rate if lookup is unavailable.
        }
        if (metal.value !== selectedMetal || fields.loan_date.value !== loanDate) return;
        if (suggestedRate === null) {
            suggestion.textContent = "No suggested rate available. Enter the agreed rate.";
            return;
        }
        suggestion.textContent = "Suggested rate " + percent.format(Number(suggestedRate)) + "% per month.";
        applyRate.hidden = false;
        applyRate.onclick = () => {
            rate.value = suggestedRate;
            applyRate.hidden = true;
            refreshAmounts();
        };
    }

    function connect(row) {
        const item = article(row);
        rows.push(item);
        row.querySelector('[name$="-appraised_value"]').addEventListener("input", refreshAmounts);
        row.querySelector("[data-remove-article]")?.addEventListener("click", event => {
            event.preventDefault();
            rows.splice(rows.indexOf(item), 1);
            row.remove();
            rows.forEach(({row}, index) => {
                for (const el of row.querySelectorAll("[name], [id], [for], [aria-describedby]")) {
                    for (const attr of ["name", "id", "for", "aria-describedby"]) {
                        if (el.hasAttribute(attr)) el.setAttribute(attr,
                            el.getAttribute(attr).replace(/collateral-\d+-/g, "collateral-" + index + "-"));
                    }
                }
            });
            fields["collateral-TOTAL_FORMS"].value = rows.length;
            refreshAmounts();
            add.focus();
        });
        item.amount.addEventListener("input", refreshAmounts);
        item.rate.addEventListener("input", refreshAmounts);
        item.metal.addEventListener("change", () => refreshRate(item));
        refreshRate(item);
    }
    container.querySelectorAll("[data-edit-collateral]").forEach(connect);
    if (add) add.type = "button";
    add?.addEventListener("click", event => {
        event.preventDefault();
        const template = loanEditForm.querySelector("#edit-article-template");
        container.insertAdjacentHTML("beforeend", template.innerHTML.replaceAll("__prefix__", String(rows.length)));
        const row = container.lastElementChild;
        connect(row);
        fields["collateral-TOTAL_FORMS"].value = rows.length;
        refreshAmounts();
        row.querySelector('[name$="-description"]').focus();
    });
    const tenureLabel = loanEditForm.querySelector("[data-direct-tenure-label]");
    fields.loan_date.addEventListener("change", () => {
        rows.forEach(refreshRate);
    });
    fields.tenure_months.addEventListener("input", () => {
        tenureLabel.textContent = fields.tenure_months.value;
    });
    fields.principal_outstanding.addEventListener("input", () => {
        fields.use_suggested_principal.checked = false;
        refreshAmounts();
    });
    fields.use_suggested_principal.addEventListener("change", refreshAmounts);
    refreshAmounts();
    summary.hidden = false;
}
