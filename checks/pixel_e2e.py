"""Live CLI, local HTTP, SSE transport and offline browser gate. Run with the host Python."""
import argparse
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BIRTH = ["--solar", "2000-01-01 12:00", "--latitude", "39.9", "--longitude", "116.4",
         "--target-year", "2026"]
ARGS = {
    "bazi": [*BIRTH, "--gender", "male"],
    "ziwei": [*BIRTH, "--gender", "female"],
    "liuyao": ["--at", "2000-01-01 12:00", "--lines", "977777"],
    "astrology": [*BIRTH, "--transit-at", "2026-07-01T04:00:00Z"],
    "tarot": ["--spread", "celtic", "--seed", "42"],
    "cross": [*BIRTH, "--gender", "male"],
}


def generate(root):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    env.pop("PYTHONPATH", None)
    for key, args in ARGS.items():
        path = root / key
        prefix = ["uv", "run", "interfaces/cli.py"]
        cmd = ["cross"] if key == "cross" else ["chart", key]
        for sub in ([*cmd, *args, "--out", path], ["render-html", key, "--session", path]):
            subprocess.run(prefix+sub, check=True, env=env, cwd=ROOT, encoding="utf-8")
        for name in ("chart.json", "chart.md", "report.html"):
            raw = (path / name).read_text(encoding="utf-8")
            assert raw and "�" not in raw
            if name.endswith(".json"):
                assert json.loads(raw)["input"]
        assert "data:image/png" in raw and "data:image/svg+xml" in raw and "https://" not in raw


def assert_layout(frame):
    assert frame.locator("html").evaluate("e=>e.scrollWidth<=e.clientWidth")
    assert "�" not in frame.locator("body").inner_text()
    assert frame.locator(".pixel, .art img").evaluate_all(
        "els=>els.length>0 && els.every(e=>getComputedStyle(e).imageRendering==='pixelated')")


def offline(page, root, width, captures):
    for key in ARGS:
        page.set_content((root / key / "report.html").read_text(encoding="utf-8"))
        assert_layout(page)
        page.locator("label").first.click()
        assert page.locator("input").first.is_checked()
        if key in ("ziwei", "cross"):
            palace = page.locator(".palace[aria-pressed=false]").first
            name = palace.locator("b").inner_text()
            palace.click()
            assert name in page.locator("output").first.inner_text()
        if key in ("astrology", "cross"):
            sun = page.locator(".planet[data-body='太阳']")
            sun.click()
            assert "太阳" in page.locator("output").last.inner_text()
            assert page.locator(".aspect").evaluate_all("els=>els.some(e=>e.style.opacity==='1')")
            sun.press("Enter")
            assert sun.get_attribute("aria-pressed") == "false"
        if key == "liuyao":
            assert page.locator(".yao path").count() == 12
        if key == "tarot":
            assert page.locator(".card").count() == 10
        page.locator("#theme").click()
        assert page.locator("body.night").count() == 1
        assert_layout(page)
        if captures:
            page.screenshot(path=captures/f"{key}-{width}.png", full_page=True)


def online(page, url, width, captures, *, standalone=False):
    assert page.goto(url).status == 200
    assert page.request.get(url+"/health").status == 200
    assert page.locator(".choice").count() == 6
    assert page.locator(".art img").evaluate_all("els=>els.every(e=>e.naturalWidth>0)")
    if captures:
        prefix = "standalone" if standalone else "home"
        page.screenshot(path=captures/f"{prefix}-{width}.png", full_page=True)
    page.locator("#help").click()
    page.keyboard.press("Escape")
    page.locator("#theme").click()
    assert_layout(page)
    page.locator("#theme").click()
    for key in ARGS:
        page.locator(f'[data-system="{key}"]').click()
        if key == "ziwei":
            page.select_option('[name=calendar]', "lunar")
            page.fill('[name=lunar]', "2000-01-01 12:00")
        elif key not in ("tarot", "liuyao"):
            page.fill('[name=solar]', "2000-01-01T12:00")
        if key in ("bazi", "ziwei"):
            page.fill('[name=city]', "北京")
        if key in ("astrology", "cross"):
            page.fill('[name=latitude]', "39.9")
            page.fill('[name=longitude]', "116.4")
        if key == "liuyao":
            page.fill('[name=at]', "2000-01-01T12:00")
        assert_layout(page)
        with page.expect_response(lambda res: "/chart/" in res.url) as chart:
            page.click("#submit")
        assert chart.value.status == 200, (key, chart.value.status)
        page.locator("#download").wait_for()
        frame = page.frames[-1]
        frame.locator(".hero").wait_for()
        assert_layout(frame)
        with page.expect_download() as download:
            page.click("#download")
        assert download.value.suggested_filename == "report.html"
        assert download.value.path().read_text(encoding="utf-8") == page.locator("iframe").get_attribute("srcdoc")
        assert_layout(page)
        if standalone:
            assert "本地版" in page.title() and not page.locator("#advice").count()
            assert "ticket" not in chart.value.json()
            assert "本盘导读" in frame.locator("body").inner_text()
            assert "会诊" not in frame.locator("body").inner_text()
        elif key == "tarot":
            page.click("#advice summary")
            page.check('[value=council]')
            assert page.locator("textarea").is_visible()
            page.check('[value=fast]')
            page.check("#consent")
            with page.expect_response(lambda res: res.url.endswith("/consult")) as stream:
                page.click("#model button")
            assert stream.value.status == 200
            assert "text/event-stream" in stream.value.headers["content-type"]
            page.wait_for_function("document.querySelector('#phase').textContent.includes('未完成')")
            assert page.locator("progress").get_attribute("value") == "1"
            assert_layout(page)


def run(root, captures):
    generate(root)
    run_server(root, captures, standalone=False)
    run_server(root, captures, standalone=True)


def run_server(root, captures, *, standalone):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = str(sock.getsockname()[1])
    url = "http://127.0.0.1:" + port
    # Exercise real missing-CLI handling without sending inputs to a paid external model.
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PATH="")
    if standalone:
        env.pop("PYTHONPATH", None)
        python = subprocess.check_output(
            ["uv", "run", "--offline", "--frozen", "python", "-c", "import sys;print(sys.executable)"],
            cwd=ROOT, env={k:v for k,v in os.environ.items() if k != "PYTHONPATH"},
            encoding="utf-8").strip()
        command = [python, "-m", "interfaces.local_app", "--port", port]
    else:
        command = [sys.executable, "-m", "uvicorn", "interfaces.web_api:app",
                   "--host", "127.0.0.1", "--port", port, "--no-access-log"]
    server = subprocess.Popen(command, env=env, cwd=ROOT, encoding="utf-8")
    try:
        for _ in range(100):
            if server.poll() is not None:
                raise RuntimeError("Web 服务启动失败")
            try:
                with urlopen(url+"/health", timeout=3) as r:
                    assert r.status == 200
                break
            except OSError:
                time.sleep(.1)
        else:
            raise TimeoutError("等待 Web 服务超时")
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
            for width in (1280, 375):
                for local in ((False,) if standalone else (True, False)):
                    errors = []
                    page = browser.new_page(viewport={"width":width, "height":900}, offline=local,
                                            reduced_motion="reduce")
                    page.set_default_timeout(10000)
                    page.on("pageerror", lambda err: errors.append(str(err)))
                    page.on("console", lambda msg: errors.append(msg.text[:100]) if msg.type=="error" else None)
                    page.on("request", lambda req: errors.append(req.url[:100])
                            if local or not req.url.startswith(url+"/") else None)
                    if local:
                        offline(page,root,width,captures)
                    else:
                        online(page, url, width, captures, standalone=standalone)
                    assert not errors, errors
                    page.close()
                    print("offline" if local else "standalone" if standalone else "online", width, "6/6 passed", flush=True)
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--captures", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        run(Path(directory),args.captures)
