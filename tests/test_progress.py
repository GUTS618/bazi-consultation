from pathlib import Path

from scripts.check_progress import complete


def test_completion_requires_full_checklist_status_and_receipt():
    progress = (Path(__file__).resolve().parents[1] / "PROGRESS.md").read_text(encoding="utf-8")
    finished = progress.replace("STATUS: IN PROGRESS", "STATUS: ALL PHASES COMPLETED & VERIFIED")
    finished = finished.replace("- [ ]", "- [x]") + "\nFINAL E2E: PASS\n"
    assert complete(finished)
    assert not complete(finished.replace("- [x] 3.2", "- [ ] 3.2"))
    assert not complete(finished.replace("- [x] 4.1", "- [x] 4.2"))
    assert not complete(finished.replace("FINAL E2E: PASS", ""))
    assert not complete(finished + "FINAL E2E: FAIL\n")
    assert not complete(finished.replace("STATUS: ALL", "STATUS: NOT ALL"))
