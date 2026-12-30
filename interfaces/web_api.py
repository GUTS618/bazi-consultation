"""Local FastAPI adapter. One-use in-memory chart tickets keep stochastic charts stable."""
import asyncio
from collections import OrderedDict
import json
from pathlib import Path
import secrets
from tempfile import TemporaryDirectory
from threading import Event, Lock
from time import monotonic
from typing import Literal

from fastapi import FastAPI, HTTPException, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, StreamingResponse

import jsonschema
from pydantic import BaseModel, ConfigDict, Field

from core.council import Council, SAFETY
from core.html_report import render_html
from core.pixel_assets import ROOT
from core.protocol import ChartPacket, EngineRegistry
from interfaces.chart_input import ChartInputError, compute_chart
from interfaces.workshop import home

app = FastAPI(title="多术数排盘", docs_url=None, redoc_url=None)
registry = EngineRegistry()
_tickets: OrderedDict[str, tuple[float, ChartPacket]] = OrderedDict()
_lock = Lock()
NO_STORE = {"Cache-Control": "no-store"}


class BodyLimit:
    """Bound both Content-Length and chunked bodies before parsing JSON."""

    LIMIT = 96 * 1024

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST":
            return await self.app(scope, receive, send)
        error = JSONResponse({"detail": "请求超过 96 KiB，请缩短输入。"},
                             status_code=413, headers=NO_STORE)
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            if len(chunk) + len(body) > self.LIMIT:
                return await error(scope, receive, send)
            body.extend(chunk)
            if not message.get("more_body", False):
                break

        pending = True

        async def replay():
            nonlocal pending
            if pending:
                pending = False
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await receive()

        await self.app(scope, replay, send)


app.add_middleware(BodyLimit)


class Inputs(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    solar: str | None = Field(None, max_length=40)
    lunar: str | None = Field(None, max_length=40)
    leap: bool = False
    pillars: str | None = Field(None, max_length=40)
    gender: Literal["male", "female"] | None = None
    city: str | None = Field(None, max_length=80)
    longitude: float | None = Field(None, ge=-180, le=180)
    latitude: float | None = Field(None, ge=-90, le=90)
    zone: str | None = Field(None, max_length=128)
    fold: Literal[0, 1] | None = None
    target_year: int | None = Field(None, ge=2, le=9998)
    sect: Literal[1, 2] = 2
    start_age: int | None = Field(None, ge=0, le=120)
    house_system: Literal["whole", "placidus"] = "whole"
    transit_at: str | None = Field(None, max_length=48)
    spread: Literal["triangle", "choice", "celtic", "relationship"] = "triangle"
    seed: int | None = None
    at: str | None = Field(None, max_length=40)
    method: Literal["coins", "time"] | None = None
    lines: str | None = Field(None, pattern="^[6789]{6}$")
    numbers: list[int] | None = Field(None, min_length=2, max_length=3)
    question: str | None = Field(None, max_length=1500)


class Consult(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    ticket: str = Field(min_length=24, max_length=80)
    mode: Literal["fast", "council"]
    primary: dict | None = None
    force_round2: bool = False
    report: bool = False


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    return JSONResponse({"detail": "请求字段或类型不合法"}, status_code=422, headers=NO_STORE)


def _purge():
    while _tickets and next(iter(_tickets.values()))[0] <= monotonic():
        _tickets.popitem(last=False)


@app.get("/", response_class=HTMLResponse)
def index():
    policy = ("default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
              "img-src 'self' data:; connect-src 'self'; frame-src 'self'; "
              "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
    return HTMLResponse(home(), headers={**NO_STORE, "Content-Security-Policy": policy})


@app.get("/sky.png")
def sky():
    return FileResponse(ROOT / "sky.png", media_type="image/png")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chart/{system}")
def chart(system: str, inputs: Inputs, response: Response, prepare: bool = False,
          report: bool = False):
    try:
        engine = registry.get(system)
    except KeyError:
        raise HTTPException(404, "未知系统") from None
    try:
        packet = compute_chart(engine, inputs.model_dump(exclude_unset=True, exclude_none=True))
    except ChartInputError as exc:
        if exc.zones:
            return JSONResponse({"detail": str(exc), "zones": exc.zones}, status_code=422, headers=NO_STORE)
        raise HTTPException(422, str(exc), headers=NO_STORE) from None
    ticket = None
    if prepare:
        ticket = secrets.token_urlsafe(32)
        with _lock:
            _purge()
            if len(_tickets) >= 64:
                _tickets.popitem(last=False)
            _tickets[ticket] = (monotonic() + 600, packet)
    response.headers.update(NO_STORE)
    data = dict(system=system, chart_data=packet.chart_data, chart_md=packet.chart_md,
                warnings=packet.warnings, ticket=ticket, notice=SAFETY)
    if report:
        data["report_html"] = render_html(system, packet.chart_data)
    return data


def _event(name, data):
    return f"event: {name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


class ConsultationStream(StreamingResponse):
    """Watch the socket even when the worker is waiting for a CLI response."""

    def __init__(self, packet: ChartPacket, request: Consult):
        self.cancelled = Event()
        super().__init__(_stream(packet, request, self.cancelled), media_type="text/event-stream",
                         headers={**NO_STORE, "X-Accel-Buffering": "no"})

    async def __call__(self, scope, receive, send):
        async def watch():
            await self.listen_for_disconnect(receive)
            self.cancelled.set()

        async with asyncio.TaskGroup() as group:
            listener = group.create_task(watch())
            try:
                await self.stream_response(send)
            except OSError:
                # A closed socket can also be reported by ASGI's send().
                pass
            finally:
                self.cancelled.set()
                listener.cancel()


def _stream(packet: ChartPacket, request: Consult, cancelled: Event):
    try:
        with TemporaryDirectory() as folder:
            council = Council(registry.get(packet.system), Path(folder), packet)
            if request.mode == "council":
                (Path(folder) / "gemini_round1.json").write_text(
                    json.dumps(request.primary, ensure_ascii=False), encoding="utf-8")
            yield _event("round1", {"mode": request.mode})
            result = {"round1": council.round1(request.mode, cancelled=cancelled)}
            if request.mode == "council":
                yield _event("compare", {})
                result["comparison"] = council.compare(request.force_round2)
                if result["comparison"]["needs_round2"]:
                    yield _event("round2", {})
                    result["round2"] = council.round2(request.force_round2, cancelled=cancelled)
            if request.report:
                result["report_html"] = render_html(packet.system, packet.chart_data,
                                                    diagnoses=council.read_results())
            yield _event("done", result)
    except (OSError, ValueError, RuntimeError, jsonschema.ValidationError):
        if cancelled.is_set():
            return
        yield _event("error", {"message": "会诊未完成，请检查模型可用性、网络与结构校验。"})


@app.post("/consult")
def consult(request: Consult):
    with _lock:
        _purge()
        item = _tickets.get(request.ticket)
    if not item:
        raise HTTPException(404, "凭证已失效，请重新排盘")
    packet = item[1]
    if request.mode == "council":
        if not request.primary:
            raise HTTPException(422, "须先提供独立初诊")
        try:
            Council.validate_diagnosis(registry.get(packet.system), request.primary, "gemini")
        except (RuntimeError, jsonschema.ValidationError):
            raise HTTPException(422, "主模型初诊未通过校验") from None
    elif request.primary is not None or request.force_round2:
        raise HTTPException(422, "快速模式仅进行独立初诊")
    with _lock:
        _purge()
        if not _tickets.pop(request.ticket, None):
            raise HTTPException(404, "凭证已使用或过期")
    return ConsultationStream(packet, request)
