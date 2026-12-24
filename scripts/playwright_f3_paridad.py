import argparse
import re
from pathlib import Path

from playwright.sync_api import Page, expect, sync_playwright


def login(page: Page, base_url: str, password: str) -> None:
    page.goto(f"{base_url}/")
    if "/accounts/login/" in page.url:
        page.locator("#id_username").fill("demo")
        page.locator("#id_password").fill(password)
        page.get_by_role("button", name="Entrar").click()
    expect(page.locator("#global-anio")).to_be_visible()


def open_sections(page: Page) -> None:
    costos_toggle = page.locator("#section-costos .section-toggle")
    if costos_toggle.get_attribute("aria-expanded") != "true":
        costos_toggle.click()
    expect(page.locator("#cost-month-panel")).to_be_visible()
    ingresos_toggle = page.locator("#section-ingresos .section-toggle")
    if ingresos_toggle.get_attribute("aria-expanded") != "true":
        ingresos_toggle.click()
    expect(page.locator("#income-panel")).to_be_visible()
    for section in ("resumen", "costos", "ingresos"):
        expect(page.locator(f"#section-{section} .section-toggle")).to_have_attribute("aria-expanded", "true")


def verify_retry(page: Page, base_url: str) -> None:
    failed_costs = re.compile(rf"^{re.escape(base_url)}/costos/\?")

    def fail_network(route):
        route.abort("failed")

    page.route(failed_costs, fail_network)
    page.locator("#section-costos .section-toggle").click()
    retry = page.get_by_role("button", name="Reintentar")
    expect(retry).to_be_visible()
    expect(page.locator("#section-costos-content [role=alert]")).to_be_visible()

    page.unroute(failed_costs, fail_network)
    retry.click()
    expect(page.locator("#cost-month-panel")).to_be_visible()


def verify_expense_dialog(page: Page) -> None:
    opener = page.get_by_role("button", name="+ Gasto")
    opener.click()
    dialog = page.locator("#quick-expense-dialog")
    expect(dialog).to_be_visible()
    expect(dialog).to_have_attribute("aria-modal", "true")
    expect(page.locator("#id_monto")).to_be_focused()
    page.keyboard.press("Escape")
    expect(dialog).not_to_be_visible()
    expect(opener).to_be_focused()

    opener.click()
    page.mouse.click(5, 5)
    expect(dialog).not_to_be_visible()
    expect(opener).to_be_focused()

    opener.click()
    page.get_by_role("button", name="Cancelar").click()
    expect(dialog).not_to_be_visible()
    expect(opener).to_be_focused()


def open_year_dialog(page: Page) -> None:
    page.locator("#cost-month-panel .cost-view-switch a", has_text="Año").click()
    expect(page.locator("#cost-year-panel")).to_be_visible()
    page.locator("#cost-year-panel .year-cell").first.click()
    dialog = page.locator("#cost-year-panel .month-dialog")
    expect(dialog).to_be_visible()
    expect(dialog).to_have_attribute("aria-modal", "true")


def verify_year_dialog(page: Page) -> None:
    open_year_dialog(page)
    page.keyboard.press("Escape")
    expect(page.locator(".month-dialog")).not_to_be_visible()
    expect(page).not_to_have_url(re.compile(r"popup=1"))


def capture(page: Page, folder: Path, prefix: str) -> None:
    page.screenshot(path=folder / f"{prefix}-sections.png", full_page=True)
    page.get_by_role("button", name="+ Gasto").click()
    expect(page.locator("#quick-expense-dialog")).to_be_visible()
    page.screenshot(path=folder / f"{prefix}-gasto-modal.png", full_page=True)
    page.keyboard.press("Escape")
    open_year_dialog(page)
    page.screenshot(path=folder / f"{prefix}-anio-modal.png", full_page=True)
    page.keyboard.press("Escape")


def main() -> None:
    parser = argparse.ArgumentParser(description="Verifica y captura la interfaz de Finanzas con Playwright.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--demo-password", default="demo-local-only")
    parser.add_argument("--year", type=int, default=2026)
    parser.add_argument("--month", type=int, default=12)
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--capture-dir", type=Path, default=Path("docs/evidence/f3-paridad-pr-b"))
    args = parser.parse_args()
    base_url = args.base_url.rstrip("/")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        checks = browser.new_page(viewport={"width": 1280, "height": 900})
        login(checks, base_url, args.demo_password)
        checks.locator("#global-anio").select_option(str(args.year))
        checks.locator("#global-mes").select_option(str(args.month))
        verify_retry(checks, base_url)
        open_sections(checks)
        verify_expense_dialog(checks)
        verify_year_dialog(checks)
        checks.close()
        print("Playwright: reintento de red, contenido recuperado, Esc, fondo, foco y aria-modal verificados.")

        if not args.verify_only:
            args.capture_dir.mkdir(parents=True, exist_ok=True)
            for width, label in ((1280, "escritorio-1280"), (390, "celular-390")):
                for theme in ("claro", "oscuro"):
                    context = browser.new_context(viewport={"width": width, "height": 900})
                    context.add_init_script(f"localStorage.setItem('finanzas-theme', '{theme}')")
                    page = context.new_page()
                    login(page, base_url, args.demo_password)
                    page.locator("#global-anio").select_option(str(args.year))
                    page.locator("#global-mes").select_option(str(args.month))
                    open_sections(page)
                    capture(page, args.capture_dir, f"{label}-{theme}")
                    context.close()
            print(f"Capturas guardadas en {args.capture_dir.resolve()}")
        browser.close()


if __name__ == "__main__":
    main()
