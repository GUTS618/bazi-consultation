"""Optional MCP host. No model calls or filesystem tool parameters."""
from typing import Any, Literal

from mcp.server.fastmcp import FastMCP

from core.html_report import render_html as render_report
from interfaces.chart_input import compute_chart
from core.protocol import EngineRegistry

mcp = FastMCP("multi-divination")
registry = EngineRegistry()


def _chart(system: str, args: dict[str, Any]) -> dict[str, Any]:
    return compute_chart(registry.get(system), args).chart_data


@mcp.tool()
def bazi(solar: str | None = None, lunar: str | None = None, pillars: str | None = None,
         gender: str | None = None, city: str | None = None, longitude: float | None = None,
         latitude: float | None = None, zone: str | None = None, fold: int | None = None,
         leap: bool = False, sect: int = 2, target_year: int | None = None,
         start_age: int | None = None) -> dict[str, Any]:
    """八字排盘。solar、lunar、pillars 三选一，海外出生提供经纬度，可指定 IANA 时区。"""
    return _chart("bazi", locals())


@mcp.tool()
def ziwei(gender: Literal["male", "female"], solar: str | None = None, lunar: str | None = None,
          leap: bool = False, city: str | None = None, longitude: float | None = None,
          latitude: float | None = None, zone: str | None = None, fold: int | None = None,
          target_year: int | None = None) -> dict[str, Any]:
    """紫微十二宫与四化。solar 或 lunar 二选一，闰月设 leap，重复时刻用 fold 区分。"""
    return _chart("ziwei", locals())


@mcp.tool()
def liuyao(at: str, method: Literal["coins", "time"] | None = None,
           lines: str | None = None, numbers: list[int] | None = None) -> dict[str, Any]:
    """东八区起卦。选 method=coins 或 time、初爻到上爻六位 6/7/8/9 的 lines、两个或三个正整数 numbers 之一。"""
    return _chart("liuyao", locals())


@mcp.tool()
def tarot(spread: str = "triangle", seed: int | None = None) -> dict[str, Any]:
    """韦特牌阵 triangle、choice、celtic、relationship。seed 仅用于复现，下载报告请复用本次结果。"""
    return _chart("tarot", locals())


@mcp.tool()
def astrology(solar: str, latitude: float, longitude: float, zone: str | None = None, fold: int | None = None,
              house_system: str = "whole", target_year: int | None = None,
              transit_at: str | None = None) -> dict[str, Any]:
    """使用当地出生时分和经纬度，时区可自动匹配。极圈内选 whole，transit_at 须带时区。"""
    return _chart("astrology", locals())


@mcp.tool()
def cross(solar: str, latitude: float, longitude: float, gender: Literal["male", "female"],
          zone: str | None = None, fold: int | None = None, house_system: str = "whole", target_year: int | None = None,
          transit_at: str | None = None, sect: int = 2) -> dict[str, Any]:
    """同一公历生时与坐标并行排八字、紫微和占星。自定行运时刻需落在当地 target_year。"""
    return _chart("cross", locals())


@mcp.tool()
def render_html(system: Literal["bazi", "ziwei", "liuyao", "tarot", "astrology", "cross"],
                chart: dict) -> str:
    """传入同名排盘工具原样返回的 JSON，返回离线 HTML 字符串，不读写文件。"""
    try:
        return render_report(system, chart)
    except (KeyError, ValueError, TypeError, IndexError, AttributeError, StopIteration):
        raise ValueError("排盘内容不完整或系统不符") from None


if __name__ == "__main__":
    mcp.run(transport="stdio")
