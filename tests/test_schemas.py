import json
from pathlib import Path
import jsonschema

ROOT = Path(__file__).resolve().parents[1]


def _assert_openai_strict_object(node: dict, path: str = "$") -> None:
    # Review Focus #5: 递归断言所有 object 均声明 additionalProperties=False 且 required 覆盖全部 properties
    if node.get("type") == "object":
        assert node.get("additionalProperties") is False, f"{path} missing additionalProperties: false"
        props = set(node.get("properties", {}).keys())
        req = set(node.get("required", []))
        assert props == req, f"{path} required mismatch: {props ^ req}"
        for k, v in node.get("properties", {}).items():
            _assert_openai_strict_object(v, f"{path}.{k}")
    elif node.get("type") == "array" and isinstance(node.get("items"), dict):
        _assert_openai_strict_object(node["items"], f"{path}[]")


def test_round1_and_round2_schemas_are_openai_strict():
    for name in ["round1_diagnosis.schema.json", "round2_critique.schema.json"]:
        schema = json.loads((ROOT / "schemas" / name).read_text(encoding="utf-8"))
        jsonschema.Draft202012Validator.check_schema(schema)
        _assert_openai_strict_object(schema)


def test_reference_manuals_cover_all_required_classics():
    c1 = (ROOT / "references" / "classical_framework.md").read_text(encoding="utf-8")
    c2 = (ROOT / "references" / "tomb_longevity_shensha.md").read_text(encoding="utf-8")
    for term in ["子平真诠", "渊海子平", "滴天髓", "神峰通考", "病药", "三命通会", "丙午"]:
        assert term in c1
    for term in ["辰", "戌", "丑", "未", "十二长生", "神煞", "刑", "害", "破", "冲"]:
        assert term in c2
