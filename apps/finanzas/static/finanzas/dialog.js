(() => {
  const focusBeforeOpen = new WeakMap();
  const dialogSelector = "dialog[data-reusable-dialog]";

  function removePopupParameter(dialog) {
    if (dialog.dataset.urlPopup !== "true") return;
    const url = new URL(window.location.href);
    url.searchParams.delete("popup");
    url.searchParams.delete("item");
    window.history.replaceState(window.history.state, "", url);
    dialog.dataset.urlPopup = "false";
  }

  function initializeDialog(dialog) {
    if (dialog.dataset.dialogReady === "true") return;
    dialog.dataset.dialogReady = "true";

    dialog.addEventListener("click", (event) => {
      if (event.target === dialog) dialog.close();
    });
    dialog.addEventListener("close", () => {
      removePopupParameter(dialog);
      const previous = focusBeforeOpen.get(dialog);
      if (previous?.isConnected) previous.focus({ preventScroll: true });
    });

    if (dialog.dataset.openOnLoad === "true") {
      dialog.showModal();
      dialog.querySelector("[autofocus]")?.focus({ preventScroll: true });
    }
  }

  function initializeDialogs(root = document) {
    if (root instanceof HTMLDialogElement && root.matches(dialogSelector)) initializeDialog(root);
    root.querySelectorAll?.(dialogSelector).forEach(initializeDialog);
  }

  document.addEventListener("click", (event) => {
    if (!(event.target instanceof Element)) return;
    const opener = event.target.closest("[data-dialog-open]");
    if (opener) {
      const dialog = document.getElementById(opener.dataset.dialogOpen);
      if (dialog instanceof HTMLDialogElement && dialog.matches(dialogSelector)) {
        initializeDialog(dialog);
        focusBeforeOpen.set(dialog, opener);
        dialog.showModal();
        dialog.querySelector("[autofocus]")?.focus({ preventScroll: true });
      }
    }
    const closer = event.target.closest("[data-dialog-close]");
    if (closer) closer.closest("dialog[open]")?.close();
  });

  document.addEventListener("DOMContentLoaded", () => initializeDialogs());
  document.addEventListener("htmx:afterRequest", (event) => {
    const path = event.detail?.pathInfo?.requestPath;
    if (!path || !new URL(path, window.location.href).searchParams.has("popup")) return;
    const url = new URL(path, window.location.href);
    const year = document.querySelector("#global-anio");
    const month = document.querySelector("#global-mes");
    if (year && url.searchParams.has("anio")) year.value = url.searchParams.get("anio");
    if (month && url.searchParams.has("mes")) month.value = url.searchParams.get("mes");
  });
  document.addEventListener("htmx:afterSwap", (event) => initializeDialogs(event.target));
})();
