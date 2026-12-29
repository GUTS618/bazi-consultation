"""Deterministic chart and consultation extension points."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import ClassVar


@dataclass(frozen=True)
class ChartPacket:
    system: str
    input_meta: dict
    warnings: list[str]
    chart_data: dict
    chart_md: str


class DivinationEngine(ABC):
    system: ClassVar[str]

    @abstractmethod
    def compute(self, **inputs) -> ChartPacket: ...

    @abstractmethod
    def load_references(self) -> str: ...

    @abstractmethod
    def get_round1_schema(self) -> dict: ...

    @abstractmethod
    def get_round2_schema(self) -> dict: ...

    @abstractmethod
    def compare_round1(self, primary: dict, peer: dict, force_round2: bool = False) -> dict:
        """Return needs_round2 and disagreements alongside system-specific facts."""

    def validate_round1(self, diagnosis: dict) -> None:
        """Optional semantic constraints beyond strict JSON Schema."""

    def round1_prompt(self, packet: ChartPacket) -> str:
        return f"独立初诊，model_role 填 codex。\n{packet.chart_md}\n{self.load_references()}"

    def round2_prompt(self, packet: ChartPacket, primary: dict, peer: dict, comparison: dict) -> str:
        import json
        evidence = json.dumps(dict(primary=primary, codex=peer, comparison=comparison),
                              ensure_ascii=False)
        return f"复核分歧，质询对方并自省。\n{packet.chart_md}\n{self.load_references()}\n{evidence}"


class EngineRegistry:
    def __init__(self):
        from engines.bazi import BaziEngine
        from engines.ziwei import ZiweiEngine
        from engines.liuyao import LiuyaoEngine
        self._engines: dict[str, DivinationEngine] = {}
        self.register(BaziEngine())
        self.register(ZiweiEngine())
        self.register(LiuyaoEngine())

    def register(self, engine: DivinationEngine) -> None:
        if not isinstance(engine, DivinationEngine):
            raise TypeError("插件须实现 DivinationEngine")
        if not engine.system.strip() or engine.system in self._engines:
            raise ValueError(f"无效或重复的插件名: {engine.system}")
        self._engines[engine.system] = engine

    def get(self, system: str) -> DivinationEngine:
        return self._engines[system]
