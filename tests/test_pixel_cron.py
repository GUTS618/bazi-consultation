from pathlib import Path
import subprocess

import pytest


def test_schedule_does_not_replace_existing_jobs():
    from scripts.pixel_iteration import edit_crontab
    before = "# personal jobs\n45 0 * * * echo existing\n"
    args = (Path("tools and data/model's 100%"), "python3", "/bin")
    result = edit_crontab(before,*args)
    assert result.startswith(before) and result.count("0 */3 * * *")==1
    assert "pixel_iteration.py" in result and r"\%" in result
    assert edit_crontab(result,*args)==result
    assert edit_crontab(result,*args,remove=True)==before


def test_schedule_protects_stable_baseline():
    from scripts.pixel_iteration import allowed, pending, quota
    assert not any(allowed(p) for p in ["PROGRESS.md", ".github/workflows/job.yml",
        "sessions/notes.txt","main", "scripts/pixel_iteration.py", "pyproject.toml", "uv.lock"])
    assert allowed("core/pixel_assets.py") and allowed("ITERATION_BACKLOG.md")
    assert pending("- [x] A1 done\n- [ ] D2 test")
    assert not pending("- [x] D3 done")
    assert quota("Error: insufficient_quota") and not quota("Ran test_quota.py")


def test_cron_check_local_clone(tmp_path):
    from scripts.pixel_iteration import run_job, BRANCH
    def git(*args):
        return subprocess.run(["git", *args],cwd=tmp_path,check=True,encoding="utf-8",capture_output=True).stdout

    git("init","-b",BRANCH)
    for name,content in [("ITERATION_BACKLOG.md","- [x] D3 done"), ("PROGRESS.md","verified")]:
        (tmp_path / name).write_text(content,encoding="utf-8")
    git("add",".")
    git("-c","user.name=Test","-c","user.email=test@localhost.invalid","commit","-m","test")
    assert run_job(str(tmp_path),tmp_path/"paused")=="done"
    assert not git("status","--porcelain")


def test_pause_skips_even_without_network(tmp_path):
    from scripts.pixel_iteration import run_job
    marker = tmp_path / "paused"
    marker.write_text("quota", encoding="utf-8")
    assert run_job("no-such-repo", marker) == "paused"


def test_reject_bad_schedule_path():
    from scripts.pixel_iteration import edit_crontab
    with pytest.raises(ValueError):
        edit_crontab("", Path("x\nmalformed"),"python3","/bin")
