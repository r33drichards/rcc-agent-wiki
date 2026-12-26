const feedback = document.querySelector("#copy-status");
const treemap = document.querySelector(".treemap-tiles");

if (treemap) {
  const readout = document.querySelector("#treemap-readout");
  const showTile = (event) => {
    const tile = event.target.closest(".treemap-tile");
    if (tile) readout.textContent = tile.title;
  };
  treemap.addEventListener("pointerover", showTile);
  treemap.addEventListener("focusin", showTile);
}

document.addEventListener("click", async (event) => {
  const button = event.target.closest("[data-copy]");
  if (!button) return;

  const coordinates = button.dataset.copy;
  try {
    await navigator.clipboard.writeText(coordinates);
    feedback.textContent = "Copied " + coordinates;
    button.textContent = "Copied";
    window.setTimeout(() => { button.textContent = "Copy"; }, 1200);
  } catch {
    const coordinateText = button.previousElementSibling;
    const selection = window.getSelection();
    if (coordinateText && selection) {
      const range = document.createRange();
      range.selectNodeContents(coordinateText);
      selection.removeAllRanges();
      selection.addRange(range);
    }
    feedback.textContent = "Coordinates selected";
  }
});
