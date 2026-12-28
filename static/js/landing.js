(() => {
    const search = document.querySelector("#sample-search");
    const rows = document.querySelectorAll(".register tbody tr");
    const empty = document.querySelector(".sample-result");
    function filterLoans() {
        const term = search.value.trim().toLowerCase();
        let matches = 0;
        for (const row of rows) {
            row.hidden = !row.textContent.toLowerCase().includes(term);
            if (!row.hidden) matches++;
        }
        empty.hidden = matches > 0;
    }
    search.hidden = false;
    search.addEventListener("input", filterLoans);
    filterLoans();
})();
