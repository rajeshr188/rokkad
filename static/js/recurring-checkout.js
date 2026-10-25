/* A successful callback is confirmed again on retry; never open another Checkout. */
(() => {
    const progress = document.getElementById('recurring-progress');
    const check = document.getElementById('recurring-check-status');
    let checks = 0;
    let timer = null;
    let checking = false;
    async function checkStatus() {
        if (!progress || checking) return;
        checking = true;
        if (check) check.disabled = true;
        clearTimeout(timer);
        try {
            const response = await fetch(progress.dataset.statusUrl, {
                credentials: 'same-origin', cache: 'no-store', headers: {'Accept': 'application/json'}
            });
            if (!response.ok || response.redirected) throw new Error('Status unavailable');
            const data = await response.json();
            if (typeof data.state !== 'string' || typeof data.message !== 'string') throw new Error('Invalid status');
            if (data.state !== progress.dataset.state) {
                // Reload the same owner/Workspace route, keeping validated setup navigation.
                window.location.reload();
                return;
            }
            progress.textContent = data.message;
            checks += 1;
            if (data.state === 'pending' && checks < 12) timer = setTimeout(checkStatus, 5000);
            else if (data.state === 'pending') progress.textContent += ' Confirmation is taking longer than usual. Check again later or contact billing@rokkad.com; do not pay again.';
        } catch (_) {
            progress.textContent = 'We could not check payment status. Your saved subscription is unchanged. Reload this page or contact billing@rokkad.com before paying again.';
        } finally {
            checking = false;
            if (check) check.disabled = false;
        }
    }
    if (progress && progress.dataset.state === 'pending') timer = setTimeout(checkStatus, 3000);
    if (check) check.addEventListener('click', () => { checks = 0; checkStatus(); });
    window.addEventListener('pagehide', () => clearTimeout(timer));
    const button = document.getElementById('recurring-authorize');
    if (!button) return;
    const consent = document.getElementById('recurring-consent');
    const result = document.getElementById('recurring-result');
    const token = document.querySelector('[name=csrfmiddlewaretoken]').value;
    let callback = null;
    let busy = false;
    consent.addEventListener('change', () => { button.disabled = busy || (!callback && !consent.checked); });
    async function post(url, body) {
        const response = await fetch(url, {method: 'POST', credentials: 'same-origin',
            headers: {'Content-Type': 'application/json', 'X-CSRFToken': token}, body: JSON.stringify(body)});
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'Verification is unavailable. Refresh status or contact support.');
        return data;
    }
    function ready() {
        busy = false;
        button.disabled = !callback && !consent.checked;
    }
    async function confirm() {
        busy = true;
        button.disabled = true;
        try {
            await post(button.dataset.confirmUrl, callback);
            result.textContent = 'AutoPay authorization received. Confirming your payment; please do not pay again.';
            button.textContent = 'Checking payment';
            window.location.reload();
        } catch (error) {
            result.textContent = error.message;
            button.textContent = 'Retry authorization confirmation';
            ready();
        }
    }
    button.addEventListener('click', async () => {
        if (busy) return;
        if (callback) { await confirm(); return; }
        if (!consent.checked) return;
        busy = true;
        button.disabled = true;
        try {
            if (typeof Razorpay !== 'function') throw new Error('The secure payment window could not load. Reload this page or contact billing@rokkad.com. Your subscription setup is saved.');
            const options = await post(button.dataset.startUrl, {});
            options.handler = async response => {
                callback = {razorpay_payment_id: response.razorpay_payment_id,
                            razorpay_signature: response.razorpay_signature};
                await confirm();
            };
            options.modal = {ondismiss: () => {
                if (!callback) {
                    result.textContent = 'Checkout closed. Your subscription setup is saved. If you authorized or paid, use Check subscription status before continuing.';
                    ready();
                }
            }};
            new Razorpay(options).open();
        } catch (error) { result.textContent = error.message; ready(); }
    });
})();
