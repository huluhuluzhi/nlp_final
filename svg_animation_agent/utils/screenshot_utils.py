"""Best-effort HTML screenshot: Playwright, CairoSVG, then installed Chromium."""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ScreenshotResult:
    success: bool
    path: Path
    method: str = "none"
    warning: str = ""


def capture_html_screenshot(
    html_path: Path, output_path: Path, enabled: bool = True, state: str = "full",
) -> ScreenshotResult:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if not enabled:
        return ScreenshotResult(False, output_path, warning="screenshot generation disabled by CLI")

    # Never let a PNG from a previous run masquerade as a successful current
    # capture.  This also makes screenshot_success a trustworthy experiment
    # metric when browser dependencies are missing.
    if output_path.exists():
        output_path.unlink()

    failures: list[str] = []
    try:
        _capture_with_playwright(html_path, output_path, state)
        return ScreenshotResult(True, output_path, "playwright")
    except Exception as exc:
        failures.append(f"Playwright: {exc}")

    try:
        _capture_with_cairosvg(html_path, output_path)
        return ScreenshotResult(True, output_path, "cairosvg", "; ".join(failures))
    except Exception as exc:
        failures.append(f"CairoSVG: {exc}")

    try:
        _capture_with_system_chromium(html_path, output_path, state)
        return ScreenshotResult(True, output_path, "system_chromium", "; ".join(failures))
    except Exception as exc:
        failures.append(f"system Chromium: {exc}")
    return ScreenshotResult(False, output_path, warning="; ".join(failures))


def capture_svg_screenshot(
    svg_path: Path, output_path: Path, enabled: bool = True,
) -> ScreenshotResult:
    """Capture a standalone SVG in its explicit final/snapshot state."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if not enabled:
        return ScreenshotResult(False, output_path, warning="screenshot generation disabled by CLI")
    if output_path.exists():
        output_path.unlink()
    failures: list[str] = []
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch(headless=True)
            except Exception:
                browser = playwright.chromium.launch(channel="msedge", headless=True)
            page = browser.new_page(viewport={"width": 1500, "height": 950}, device_scale_factor=1)
            page.goto(svg_path.resolve().as_uri(), wait_until="networkidle")
            page.evaluate("""() => {
              const root=document.documentElement;
              root.classList.add('snapshot'); root.dataset.state='snapshot';
            }""")
            page.wait_for_timeout(120)
            page.screenshot(path=str(output_path), full_page=False, animations="disabled", timeout=15000)
            browser.close()
        return ScreenshotResult(True, output_path, "playwright_svg")
    except Exception as exc:
        failures.append(f"Playwright SVG: {exc}")
    try:
        import cairosvg
        svg = svg_path.read_text(encoding="utf-8").replace('data-state="animated"', 'data-state="snapshot"')
        cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=str(output_path), output_width=1500)
        return ScreenshotResult(True, output_path, "cairosvg_svg", "; ".join(failures))
    except Exception as exc:
        failures.append(f"CairoSVG SVG: {exc}")
    try:
        _capture_with_system_chromium(svg_path, output_path, "full")
        return ScreenshotResult(True, output_path, "system_chromium_svg", "; ".join(failures))
    except Exception as exc:
        failures.append(f"system Chromium SVG: {exc}")
    return ScreenshotResult(False, output_path, warning="; ".join(failures))


def _screenshot_uri(html_path: Path, state: str = "full") -> str:
    return html_path.resolve().as_uri() + f"?screenshot={state}"


def _capture_with_playwright(html_path: Path, output_path: Path, state: str = "full") -> None:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch(headless=True)
        except Exception:
            # Reuse the Edge installation present on virtually all supported Windows systems.
            browser = playwright.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 1400, "height": 900}, device_scale_factor=1)
        page.goto(_screenshot_uri(html_path, state), wait_until="networkidle")
        if state == "full":
            page.evaluate("""() => {
                document.body.classList.add('static-full', 'screenshot-mode');
                document.body.classList.remove('demo-mode');
                if (window.infographicAnimation) window.infographicAnimation.showStaticDiagram();
            }""")
        page.wait_for_timeout(500)
        page.screenshot(path=str(output_path), full_page=True)
        browser.close()


def _capture_with_cairosvg(html_path: Path, output_path: Path) -> None:
    import cairosvg

    html = html_path.read_text(encoding="utf-8")
    match = re.search(r"<svg\b[^>]*>.*?</svg>", html, re.IGNORECASE | re.DOTALL)
    if not match:
        raise RuntimeError("inline SVG not found")
    svg = match.group(0)
    # Resolve the relative background image for standalone SVG conversion.
    bg_dir = (html_path.parent.parent / "backgrounds").resolve().as_uri() + "/"
    svg = svg.replace('href="../backgrounds/', f'href="{bg_dir}')
    cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=str(output_path), output_width=1200)


def _capture_with_system_chromium(html_path: Path, output_path: Path, state: str = "full") -> None:
    candidates = [
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    ]
    executable = next((path for path in candidates if path.exists()), None)
    if executable is None:
        command = shutil.which("msedge") or shutil.which("chrome")
        executable = Path(command) if command else None
    if executable is None:
        raise RuntimeError("no installed Edge/Chrome executable found")
    with tempfile.TemporaryDirectory(prefix="svg_agent_browser_") as profile:
        completed = subprocess.run(
            [
                str(executable), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-sandbox",
                "--no-first-run", "--no-default-browser-check", "--disable-extensions",
                f"--user-data-dir={profile}", "--allow-file-access-from-files", "--virtual-time-budget=2500",
                "--window-size=1400,1200", f"--screenshot={output_path.resolve()}",
                _screenshot_uri(html_path, state),
            ],
            capture_output=True, timeout=30, check=False,
        )
    if completed.returncode != 0 or not output_path.exists():
        detail = completed.stderr or completed.stdout
        message = detail.decode("utf-8", errors="replace")[-500:] if detail else "headless browser failed"
        raise RuntimeError(message)
