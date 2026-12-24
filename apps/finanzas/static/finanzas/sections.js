(() => {
  function showRetry(event) {
    const element = event.detail?.elt || event.detail?.target;
    const section = element?.closest?.(".page-section");
    const message = section?.querySelector("[data-load-error]");
    if (message) message.hidden = false;
  }

  document.addEventListener("htmx:sendError", showRetry);
  document.addEventListener("htmx:responseError", showRetry);
})();
