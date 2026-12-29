"""Chart outputs shared by the legacy and unified command lines."""
import json
from pathlib import Path


COUNCIL_FILES = (
    "gemini_round1.json", "codex_round1.json", "comparison.json",
    "gemini_round2.json", "codex_round2.json",
)
RESULT_FILES = (*COUNCIL_FILES, "codex_fast.json")
CHART_FILES = {"chart.json", "chart.md", "cross_chart.json", "cross_chart.md"}


def write_chart_files(data: dict, markdown: str, *, json_path: Path | None,
                      md_path: Path | None, cross=False) -> None:
    """Preflight all outputs before writing any part of a new chart."""
    outputs = {}
    if json_path is not None:
        outputs[json_path] = json.dumps(data, ensure_ascii=False, indent=2)
        if cross:
            outputs[json_path.with_name("cross_chart.json")] = outputs[json_path]
    if md_path is not None:
        outputs[md_path] = markdown
        if cross:
            outputs[md_path.with_name("cross_chart.md")] = markdown

    for path, content in list(outputs.items()):
        if path.name.casefold() not in CHART_FILES:
            continue
        if any((path.parent / name).exists() for name in RESULT_FILES):
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                raise ValueError("该目录已有会诊记录，请用新目录排盘以免沿用旧结论")
            del outputs[path]  # Identical replay, leave existing files untouched.
    for path, content in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
