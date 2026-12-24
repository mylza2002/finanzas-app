import argparse
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PROTOTYPE = ROOT / "referencia" / "prototipo_finanzas.html"
VIEWS = ("resumen", "costos-mes", "costos-anio-dialogo", "ingresos")
WIDTHS = (1280, 390)
THEMES = ("claro", "oscuro")
COLOR_SCHEME = {"claro": "light", "oscuro": "dark"}


def select_period(page, year: int, month: int) -> None:
    page.locator("#global-anio").select_option(str(year))
    page.locator("#global-mes").select_option(str(month))
    expect(page.locator("#global-mes")).to_have_value(str(month))


def login(page, base_url: str, password: str, year: int, month: int) -> None:
    page.goto(f"{base_url}/")
    if "/accounts/login/" in page.url:
        page.locator("#id_username").fill("demo")
        page.locator("#id_password").fill(password)
        page.get_by_role("button", name="Entrar").click()
    expect(page.locator("#global-anio")).to_be_visible()
    select_period(page, year, month)


def app_state(page, view: str) -> None:
    if view == "gasto-modal":
        page.get_by_role("button", name="+ Gasto").click()
        expect(page.locator("#quick-expense-dialog")).to_be_visible()
        return
    if view == "resumen":
        return
    if view in ("costos-mes", "costos-anio-dialogo"):
        page.locator("#section-costos .section-toggle").click()
        expect(page.locator("#cost-month-panel")).to_be_visible()
        if view == "costos-mes":
            page.locator("#cost-month-panel details.item-detail summary", has_text="Mercado").click()
            expect(page.locator("#cost-month-panel details.item-detail[open]")).to_contain_text("Mercado")
            return
        page.locator("#cost-month-panel .cost-view-switch a", has_text="Año").click()
        variable_november = page.locator('.year-grid a[aria-label*="Mercado, mes 11"]')
        expect(variable_november).to_be_visible()
        variable_november.click()
        expect(page.locator("#cost-year-panel .month-dialog[open]")).to_be_visible()
        return
    page.locator("#section-ingresos .section-toggle").click()
    expect(page.locator("#income-panel")).to_be_visible()


def prototype_state(page, view: str, year: int, month: int) -> None:
    page.goto(PROTOTYPE.as_uri())
    page.evaluate("try { localStorage.removeItem('fin26'); } catch (e) {}")
    page.reload()
    page.locator("#yr").select_option(str(year))
    page.locator("#mes").select_option(str(month - 1))
    if view == "gasto-modal":
        page.locator("#fab").click()
        expect(page.locator("#qa")).to_be_visible()
        return
    index = {"resumen": 0, "costos-mes": 1, "costos-anio-dialogo": 1, "ingresos": 2}[view]
    page.locator(f'#nav button[data-n="{index}"]').click()
    if view == "costos-mes":
        page.locator('#s1 button[data-vm="mes"]').click()
        page.locator('#s1 button[data-oc="x6"]').click()
        expect(page.locator('#s1 button[data-oc="x6"]')).to_contain_text("Mercado")
    elif view == "costos-anio-dialogo":
        page.locator('#s1 button[data-vm="año"]').click()
        page.locator('#s1 button[data-dm="6|10"]').click()
        expect(page.locator("#v .mo")).to_be_visible()


def capture_pair(page, path: Path, width: int, view: str) -> None:
    if width == 390:
        selector = {
            "resumen": ("#section-resumen", "#s0"),
            "costos-mes": ("#section-costos", "#s1"),
            "costos-anio-dialogo": ("#section-costos", "#s1"),
            "ingresos": ("#section-ingresos", "#s2"),
        }.get(view)
        if selector:
            target = selector[0] if page.locator(selector[0]).count() else selector[1]
            page.evaluate(
                "selector => document.querySelector(selector)?.scrollIntoView({block: 'start'})",
                target,
            )
        else:
            page.evaluate("window.scrollTo(0, 0)")
        page.screenshot(path=str(path), full_page=False)
    else:
        page.evaluate("window.scrollTo(0, 0)")
        page.screenshot(path=str(path), full_page=True)


def comparison_html(folder: Path) -> None:
    rows = []
    for width in WIDTHS:
        for theme in THEMES:
            for view in (*VIEWS, "gasto-modal"):
                base = f"{width}-{theme}-{view}"
            note = (
                '<p class="intentional">Diferencia intencional: el prototipo conserva una fila '
                '"Sin mes asignado" heredada de la importación; la app la omite y la registra como pendiente de '
                'importación (docs/07).</p>'
                if view == "costos-mes"
                else ""
            )
            rows.append(
                f'<section><h2>{width} px · {theme.title()} · {view}</h2>{note}'
                f'<figure><figcaption>App</figcaption>'
                f'<img src="{base}-app.png" alt="App {width} px {theme} {view}"></figure>'
                f'<figure><figcaption>Prototipo DEMO</figcaption>'
                f'<img src="{base}-prototipo.png" alt="Prototipo DEMO {width} px {theme} {view}"></figure></section>'
            )
    html = """<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Comparación Finanzas · Prototipo DEMO</title><style>
body{margin:0;padding:20px;background:#eee;color:#202421;font:14px system-ui}
h1{margin-top:0}section{margin:24px 0;padding:12px;background:white;border:1px solid #ccc;border-radius:10px}
section h2{font-size:17px}
.intentional{padding:8px 10px;border-left:4px solid #bc8620;background:#fff5db}
figure{display:inline-flex;vertical-align:top;flex-direction:column;width:calc(50% - 8px);margin:0 4px}
figcaption{font-weight:700;margin:6px 0}
img{width:100%;height:80vh;object-fit:contain;object-position:top;background:#ddd;border:1px solid #bbb}
</style>
<h1>App y prototipo DEMO · noviembre de 2026</h1>
<p>Ambos lados usan datos sintéticos. Vistas a 1280 px y 390 px, en temas claro y oscuro.</p>"""
    html += "\n".join(rows) + "</html>"
    (folder / "comparacion.html").write_text(html, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8010")
    parser.add_argument("--password", default="demo-local-only")
    parser.add_argument("--year", type=int, default=2026)
    parser.add_argument("--month", type=int, default=11)
    parser.add_argument("--output", type=Path, default=ROOT / "docs" / "evidence" / "f3-paridad-demo")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for width in WIDTHS:
            for theme in THEMES:
                for view in (*VIEWS, "gasto-modal"):
                    context = browser.new_context(
                        viewport={"width": width, "height": 900}, color_scheme=COLOR_SCHEME[theme]
                    )
                    context.add_init_script("localStorage.setItem('finanzas-theme', 'auto')")
                    app = context.new_page()
                    login(app, args.base_url, args.password, args.year, args.month)
                    app_state(app, view)
                    capture_pair(app, args.output / f"{width}-{theme}-{view}-app.png", width, view)

                    prototype = context.new_page()
                    prototype_state(prototype, view, args.year, args.month)
                    capture_pair(prototype, args.output / f"{width}-{theme}-{view}-prototipo.png", width, view)
                    context.close()
                    print(f"Capturado {width}px {theme}: {view}")
        browser.close()

    comparison_html(args.output)
    print(f"Comparación: {args.output / 'comparacion.html'}")


if __name__ == "__main__":
    main()
