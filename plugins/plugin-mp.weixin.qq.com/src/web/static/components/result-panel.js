import { setResult } from "../core/utils.js";

export function createResultPanel(node) {
  return {
    set(value) {
      setResult(node, value);
    },
  };
}

export async function withButtonFeedback(button, busyLabel, task) {
  if (!button) {
    return task();
  }

  const originalHtml = button.innerHTML;
  button.disabled = true;
  button.classList.add("opacity-70", "cursor-not-allowed");
  button.innerHTML = `<span class="inline-flex items-center gap-2"><span class="inline-block h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent"></span>${busyLabel}</span>`;

  try {
    return await task();
  } finally {
    button.disabled = false;
    button.classList.remove("opacity-70", "cursor-not-allowed");
    button.innerHTML = originalHtml;
  }
}
