(() => {
  const panel = document.querySelector('[data-borrower-treemap]');
  if (!panel || !window.ResizeObserver) return;
  const list = panel.querySelector('.borrower-treemap-items');
  const toggle = panel.querySelector('[data-treemap-toggle]');
  if (!list || !toggle) return;

  const tiles = Array.from(list.children);
  const weights = tiles.map(tile => Number(tile.dataset.loanCount));
  const total = weights.reduce((sum, weight) => sum + weight, 0);

  function position(start, end, weight, x, y, width, height) {
    if (end - start === 1) {
      Object.assign(tiles[start].style, {
        left: x + 'px', top: y + 'px', width: width + 'px', height: height + 'px',
      });
      return;
    }
    // Divide along the longest side and keep both groups near half the area.
    let split = start + 1;
    let firstWeight = weights[start];
    while (split < end - 1 &&
      Math.abs(weight / 2 - firstWeight - weights[split]) <
      Math.abs(weight / 2 - firstWeight)) {
      firstWeight += weights[split++];
    }
    const fraction = firstWeight / weight;
    if (width >= height) {
      const firstWidth = width * fraction;
      position(start, split, firstWeight, x, y, firstWidth, height);
      position(split, end, weight - firstWeight, x + firstWidth, y, width - firstWidth, height);
    } else {
      const firstHeight = height * fraction;
      position(start, split, firstWeight, x, y, width, firstHeight);
      position(split, end, weight - firstWeight, x, y + firstHeight, width, height - firstHeight);
    }
  }

  function draw() {
    if (list.classList.contains('is-treemap')) {
      position(0, tiles.length, total, 0, 0, list.clientWidth, list.clientHeight);
    }
  }

  toggle.addEventListener('click', () => {
    const chartVisible = list.classList.toggle('is-treemap');
    toggle.textContent = chartVisible ? 'Show as list' : 'Show treemap';
    if (chartVisible) draw();
    else tiles.forEach(tile => tile.removeAttribute('style'));
  });
  list.classList.add('is-treemap');
  toggle.hidden = false;
  draw();
  new ResizeObserver(draw).observe(list);
})();
