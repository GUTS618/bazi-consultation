"""Loopback-only workshop. Run with uv run python -m interfaces.local_app."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from math import isfinite
import sys
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator

from core.html_report import render_html
from core.pixel_assets import ROOT
from core.protocol import EngineRegistry
from interfaces.chart_input import ChartInputError, compute_chart
from interfaces.workshop import POLICY, home

# Only accept fields used by this workshop. Chart-specific checks stay in the engines.
_INPUT = Draft202012Validator({
    "type": "object", "additionalProperties": False,
    "properties": {
        **{k: {"type": "string", "maxLength": 40} for k in ("solar", "lunar", "at")},
        "gender": {"enum": ["male", "female"]},
        "leap": {"type": "boolean"},
        "city": {"type": "string", "maxLength": 80},
        "latitude": {"type": "number", "minimum": -90, "maximum": 90},
        "longitude": {"type": "number", "minimum": -180, "maximum": 180},
        "zone": {"type": "string", "maxLength": 128},
        "fold": {"enum": [0, 1]},
        "target_year": {"type": "integer", "minimum": 1900, "maximum": 2100},
        "house_system": {"enum": ["whole", "placidus"]},
        "spread": {"enum": ["triangle", "choice", "celtic", "relationship"]},
        "seed": {"type": "integer"},
        "method": {"enum": ["coins", "time"]},
        "lines": {"type": "string", "pattern": "^[6789]{6}$", "maxLength": 6},
        "numbers": {"type": "array", "minItems": 2, "maxItems": 3,
                    "items": {"type": "integer", "minimum": 1}},
        "question": {"type": "string", "maxLength": 1500},
    },
})
_REGISTRY = EngineRegistry()


class WorkshopHandler(BaseHTTPRequestHandler):
    timeout = 10

    def log_message(self, *args):
        # Don't log request paths, which may contain sensitive data.
        pass

    def _reply(self, status, body, mime="application/json; charset=utf-8"):
        if isinstance(body, dict):
            body = json.dumps(body, ensure_ascii=False, allow_nan=False)
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", POLICY)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _local(self):
        host = f"127.0.0.1:{self.server.server_port}"
        origin = self.headers.get("Origin")
        if self.headers.get("Host") != host or origin not in (None, "http://" + host):
            self._reply(403, {"detail": "仅允许本机同源访问。"})
            return False
        return True

    def do_GET(self):
        if not self._local():
            return
        if self.path == "/":
            self._reply(200, home(local=True), "text/html; charset=utf-8")
        elif self.path == "/sky.png":
            self._reply(200, (ROOT / "sky.png").read_bytes(), "image/png")
        elif self.path == "/health":
            self._reply(200, {"status": "ok"})
        else:
            self._reply(404, {"detail": "没有这个页面。"})

    def do_POST(self):
        if not self._local():
            return
        route = urlsplit(self.path)
        try:
            if not route.path.startswith("/chart/"):
                raise KeyError
            engine = _REGISTRY.get(route.path.removeprefix("/chart/"))
        except KeyError:
            return self._reply(404, {"detail": "未知接口或术数。"})
        if route.query not in ("", "report=true"):
            return self._reply(400, {"detail": "不支持该选项。"})
        if self.headers.get_content_type() != "application/json":
            return self._reply(415, {"detail": "请使用 JSON。"})
        size = self.headers.get("Content-Length", "")
        if "Transfer-Encoding" in self.headers or not size.isascii() or not size.isdecimal():
            return self._reply(400, {"detail": "请求长度无效。"})
        if len(size) > 5 or int(size) > 96 * 1024:
            return self._reply(413, {"detail": "请求超过 96 KiB，请缩短输入。"})
        try:
            inputs = json.loads(self.rfile.read(int(size)).decode("utf-8"))
            if not _INPUT.is_valid(inputs):
                raise ValueError
            for key, value in inputs.items():
                if isinstance(value, float) and (key not in ("latitude", "longitude") or not isfinite(value)):
                    raise ValueError
                if isinstance(value, str):
                    value.encode("utf-8")
            packet = compute_chart(engine, inputs)
        except ChartInputError as exc:
            return self._reply(422, {"detail": str(exc), "zones": exc.zones})
        except (ValueError, RecursionError):
            return self._reply(422, {"detail": "请检查输入格式和数值范围。"})
        result = {"system": packet.system, "chart_md": packet.chart_md,
                  "chart_data": packet.chart_data, "warnings": packet.warnings}
        if route.query:
            result["report_html"] = render_html(packet.system, packet.chart_data)
        self._reply(200, result)


def make_server(port=8000):
    return ThreadingHTTPServer(("127.0.0.1", port), WorkshopHandler)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="星罗阁本地版")
    parser.add_argument("--port", type=int, default=8000, help="端口，0 表示自动分配")
    sys.stdout.reconfigure(encoding="utf-8")
    with make_server(parser.parse_args().port) as server:
        print(f"星罗阁本地版  http://127.0.0.1:{server.server_port}  按 Ctrl+C 退出", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
