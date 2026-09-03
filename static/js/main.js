const input = document.querySelector("[data-post-input]");
const counter = document.querySelector("[data-char-count]");

if (input && counter) {
  const updateCounter = () => {
    counter.textContent = input.value.length;
    counter.parentElement.classList.toggle("is-near-limit", input.value.length > 450);
  };

  input.addEventListener("input", updateCounter);
  updateCounter();
}

document.querySelectorAll("[data-media-input]").forEach((mediaInput) => {
  const status = mediaInput.parentElement.querySelector("[data-file-status]");
  if (!status) return;

  mediaInput.addEventListener("change", () => {
    const count = mediaInput.files.length;
    status.textContent = count ? `Выбрано файлов: ${count}` : status.dataset.emptyLabel;
  });
  status.dataset.emptyLabel = status.textContent;
});
