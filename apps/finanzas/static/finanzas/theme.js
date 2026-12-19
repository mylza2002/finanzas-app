(() => {
  const root = document.documentElement;
  const button = document.querySelector("[data-theme-toggle]");
  const label = document.querySelector("[data-theme-label]");
  const choices = ["auto", "light", "dark"];
  const names = { auto: "Automático", light: "Claro", dark: "Oscuro" };

  const setTheme = (theme) => {
    root.dataset.theme = theme;
    label.textContent = names[theme];
    try {
      localStorage.setItem("finanzas-theme", theme);
    } catch {
      // El tema automático sigue funcionando si el almacenamiento no está disponible.
    }
  };

  let initialTheme = "auto";
  try {
    const savedTheme = localStorage.getItem("finanzas-theme");
    if (choices.includes(savedTheme)) initialTheme = savedTheme;
  } catch {
    // El almacenamiento puede estar deshabilitado en algunos navegadores.
  }
  setTheme(initialTheme);

  button?.addEventListener("click", () => {
    const nextIndex = (choices.indexOf(root.dataset.theme) + 1) % choices.length;
    setTheme(choices[nextIndex]);
  });
})();
