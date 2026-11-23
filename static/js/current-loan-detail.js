// Existing collateral QR codes and return links use fragment-only destinations.
function followCollateralLink() {
  const url = new URL(window.location.href);
  if (url.hash.startsWith('#collateral-') && url.searchParams.get('tab') !== 'collateral') {
    url.searchParams.set('tab', 'collateral');
    window.location.replace(url.href);
  }
}

followCollateralLink();
window.addEventListener('hashchange', followCollateralLink);
