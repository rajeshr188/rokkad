// Compare locally with the server-verified snapshot. No inventory data is uploaded.
const input = document.getElementById("signed-copy");
const result = document.getElementById("copy-result");

input.addEventListener("change", async () => {
  const file = input.files[0];
  result.textContent = "";
  if (!file) return;
  try {
    const hash = await crypto.subtle.digest("SHA-256", await file.arrayBuffer());
    const hex = Array.from(new Uint8Array(hash), byte => byte.toString(16).padStart(2, "0")).join("");
    if (input.files[0] !== file) return;
    result.textContent = hex === input.dataset.fingerprint
      ? "This file matches the verified signed record."
      : "Different file. Choose the original signed record for this count.";
  } catch {
    result.textContent = "Unable to check this file. Use a secure connection and try again.";
  }
});
