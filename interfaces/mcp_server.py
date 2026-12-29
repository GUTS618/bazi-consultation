"""Optional MCP host. No model calls or filesystem tool parameters."""
from typing import Any, Literal

from mcp.server.fastmcp import FastMCP

from core.html_report import render_html as render_report
from core.geo_time import ZoneChoiceRequired
from core.protocol import EngineRegistry

mcp = FastMCP("multi-divination")
registry = EngineRegistry()


def _chart(system, args):
    try:
        return registry.get(system).compute(**args).chart_data
    except ZoneChoiceRequired:
        raise
    except (ValueError, TypeError, KeyError, OverflowError, RuntimeError):
        raise ValueError("请检查时间、地点和排盘参数") from None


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
    """紫微十二宫、生年与宫干四化、大限流年。"""
    return _chart("ziwei", locals())


@mcp.tool()
def liuyao(at: str, method: Literal["coins", "time"] | None = None,
           lines: str | None = None, numbers: list[int] | None = None) -> dict[str, Any]:
    """东八区起卦，method、六位爻值 lines（初至上）、报数 numbers 三选一。"""
    return _chart("liuyao", locals())


@mcp.tool()
def tarot(spread: str = "triangle", seed: int | None = None) -> dict[str, Any]:
    """韦特牌阵 triangle、choice、celtic、relationship；seed 只用于测试。"""
    return _chart("tarot", locals())


@mcp.tool()
def astrology(solar: str, latitude: float, longitude: float, zone: str | None = None, fold: int | None = None,
              house_system: str = "whole", target_year: int | None = None,
              transit_at: str | None = None) -> dict[str, Any]:
    """按当地出生时分与 IANA 时区计算本命、行运及太阳返照。"""
    return _chart("astrology", locals())


@mcp.tool()
def cross(solar: str, latitude: float, longitude: float, gender: Literal["male", "female"],
          zone: str | None = None, fold: int | None = None, house_system: str = "whole", target_year: int | None = None,
          transit_at: str | None = None, sect: int = 2) -> dict[str, Any]:
    """一次输入并行汇总八字、紫微和西方占星结构事实。"""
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
