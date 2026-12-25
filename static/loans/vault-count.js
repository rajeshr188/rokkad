(() => {
  const progress = document.getElementById("team-progress");
  const link = document.getElementById("count-link");
  if (link) link.addEventListener("click", () => link.select());

  async function update() {
    if (!document.hidden) {
      try {
        const response = await fetch("?progress=1", { cache: "no-store" });
        if (response.status === 403 || response.redirected) {
          progress.textContent = "Count closed or access changed. Reopen the session to check.";
          return;
        }
        if (!response.ok) throw new Error();
        const data = await response.json();
        if (data.status !== "OPEN") {
          progress.textContent = "Count completed. Refresh to review the results.";
          return;
        }
        document.getElementById("count-contributions").textContent = data.contributions
          .map(row => (row.recorded_by__username || "Unknown user") + " - " +
            row.articles + (row.articles === 1 ? " article" : " articles"))
          .join(" / ");
        const changed = String(data.pending) !== progress.dataset.pending;
        progress.textContent = "Team progress - " + data.pending +
          (data.pending === 1 ? " expected article pending" : " expected articles pending") +
          (changed ? ". Records below have changed. Refresh when ready." : "");
      } catch {
        progress.textContent = "Progress update unavailable. Retrying shortly.";
      }
    }
    window.setTimeout(update, 10000);
  }
  window.setTimeout(update, 10000);
})();
