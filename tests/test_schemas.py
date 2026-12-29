import json
from pathlib import Path
import jsonschema

ROOT = Path(__file__).resolve().parents[1]


def _assert_openai_strict_object(node: dict, path: str = "$") -> None:
    forbidden = {"minItems", "maxItems", "minLength", "maxLength", "uniqueItems"}
    assert not forbidden.intersection(node), f"{path}: {forbidden.intersection(node)}"
    if node.get("type") == "object":
        assert node.get("additionalProperties") is False, path
        assert set(node["properties"]) == set(node["required"]), path
    for key, child in node.items():
        if isinstance(child, dict):
            _assert_openai_strict_object(child, f"{path}.{key}")
        elif isinstance(child, list):
            for i, value in enumerate(child):
                if isinstance(value, dict):
                    _assert_openai_strict_object(value, f"{path}.{key}[{i}]")


def test_round1_and_round2_schemas_are_openai_strict():
    files = list((ROOT / "schemas").rglob("*.json"))
    assert {"round1_diagnosis.schema.json", "round2_critique.schema.json"} <= {f.name for f in files}
    for file in files:
        schema = json.loads(file.read_text(encoding="utf-8"))
        jsonschema.Draft202012Validator.check_schema(schema)
        _assert_openai_strict_object(schema)


def test_reference_manuals_cover_all_required_classics():
    c1 = (ROOT / "references" / "classical_framework.md").read_text(encoding="utf-8")
    c2 = (ROOT / "references" / "tomb_longevity_shensha.md").read_text(encoding="utf-8")
    for term in ["子平真诠", "渊海子平", "滴天髓", "神峰通考", "病药", "三命通会", "丙午"]:
        assert term in c1
    for term in ["辰", "戌", "丑", "未", "十二长生", "神煞", "刑", "害", "破", "冲"]:
        assert term in c2


def test_rejects_unsupported_keywords_in_nested_schemas():
    import pytest
    with pytest.raises(AssertionError, match="minLength"):
        _assert_openai_strict_object({"anyOf": [{"type": "string", "minLength": 1}]})
