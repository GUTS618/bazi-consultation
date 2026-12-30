"""Common safe validation feedback for untrusted Web and MCP requests."""
from typing import Any
from zoneinfo import ZoneInfoNotFoundError

from core.geo_time import ZoneChoiceRequired
from core.protocol import ChartPacket, DivinationEngine


class ChartInputError(ValueError):
    """Only expose constant hints and public IANA names to clients."""

    def __init__(self, message: str, zones: tuple[str, ...] = ()):
        super().__init__(message)
        self.zones = zones


_HINTS = {
    "极圈内 Placidus 宫尖可能无解，请显式选择 whole 整宫制": "极圈内 Placidus 宫尖无解，请改选整宫制（whole）。",
    "地理极点无法唯一确定上升点": "地理极点无法唯一确定上升点，请核对纬度。",
    "钟表时间重复，请指定 fold=0 或 fold=1": "这个时刻出现两次，请选择第一次（fold=0）或第二次（fold=1）。",
    "fold 与该时刻不符": "该时刻没有第二次记录，请将 fold 改为自动。",
    "该时区不存在此钟表时间": "当地时钟跳过了这个时间，请核对日期、时间和时区。",
    "报数须提供两个或三个正整数": "报数起卦需要两个或三个正整数。",
    "全球排盘需要同时提供纬度和经度": "请同时提供纬度和经度。",
}


def compute_chart(engine: DivinationEngine, inputs: dict[str, Any]) -> ChartPacket:
    try:
        return engine.compute(**inputs)
    except ZoneChoiceRequired as exc:
        raise ChartInputError(str(exc), exc.zones) from None
    except ZoneInfoNotFoundError:
        raise ChartInputError("无法识别 IANA 时区，请输入有效名称或留空自动匹配。") from None
    except (ValueError, TypeError, KeyError, OverflowError, RuntimeError) as exc:
        hint = _HINTS.get(str(exc), "请检查该术数所需的日期、时间、地点和排盘参数。")
        raise ChartInputError(hint) from None
