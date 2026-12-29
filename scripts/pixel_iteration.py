"""Opt-in POSIX cron runner for an isolated, non-default development branch."""
import argparse
import os
from pathlib import Path
import re
import shlex
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib

ROOT = Path(__file__).resolve().parents[1]
BRANCH = "feat/pixel-ui-polish"
BASE = "ff5d9629518a169fcb2dea8b76e057cb033e8326"
MARK = "# bazi-pixel-iteration"
TASK = """先读 ITERATION_BACKLOG.md，再查 git status 和 git log -n 5 --oneline。
仅处理首个待办的 1 至 2 个关联模块。先写失败测试并确认 RED，再实现最小改动。
不得修改 main、PROGRESS.md、工作流、调度器、依赖、原有测试断言或 Git 配置，不得自行提交、
推送、部署、安装外部依赖或访问凭据。仅用虚拟数据，不调用付费模型做接口测试。
必须运行 uv run pytest -v，再用宿主 Python 执行 checks/pixel_e2e.py 以及 pytest checks。
将实际命令与结果摘要写入 ITERATION_BACKLOG.md。如有可复现的新优化项则新增未勾选项。
无实际改进不改文件，不得伪造验收。仅允许 MIT/BSD/Apache-2.0，保留 ODbL 数据署名。"""


def edit_crontab(existing, root, python, path, remove=False):
    lines = [line for line in existing.splitlines() if not line.endswith(" "+MARK)]
    if not remove:
        cmd = shlex.join(["env", f"PATH={path}", "PYTHONUTF8=1", str(python),
                          str(root / "scripts" / "pixel_iteration.py"), "--run"])
        if "\n" in cmd or "\r" in cmd:
            raise ValueError("路径不可含换行")
        lines.append("0 */3 * * * " + cmd.replace("%", r"\%") + " " + MARK)
    return "".join(line+"\n" for line in lines)


def pending(backlog):
    return bool(re.search(r"^- \[ \] \S", backlog, re.M))


def quota(text):
    return bool(re.search(r"insufficient_quota|quota exceeded|usage limit|out of credits|额度耗尽",
                          text, re.I))


def allowed(name):
    return (name in {"README.md", "SKILL.md", "ITERATION_BACKLOG.md"} or
            (name.startswith(("assets/", "core/", "engines/", "interfaces/", "scripts/",
                              "tests/", "references/", "schemas/"))
             and name != "scripts/pixel_iteration.py"
             and Path(name).suffix in {".png", ".svg", ".py", ".js", ".css", ".html", ".md", ".json"}))


def execute(root, *cmd, **kwargs):
    return subprocess.run(cmd, cwd=root, check=True, encoding="utf-8", **kwargs)


def output(root, *cmd):
    return execute(root, *cmd, stdout=subprocess.PIPE).stdout.strip()


def git(root, *args):
    return output(root, "git", *args)


def audit(root):
    """Inspect tracked paths and common personal path, key and token patterns."""
    unsafe = re.compile(r"(?i)C:[/\\]Users[/\\]|/(?:home|Users)/[^/]+/|/workspace\x2f|"
                        r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|(?:sk-|gh[pousr]_)[a-z0-9_-]{30,}")
    for name in git(root, "ls-files", "-z").strip("\0").split("\0"):
        file = root / name
        if (file.is_symlink() or name.startswith("sessions/") or
            (file.suffix != ".png" and unsafe.search(file.read_text(encoding="utf-8")))):
            raise RuntimeError("检测到隐私、链接或会话风险，拒绝提交")
    locked = tomllib.loads((root / "uv.lock").read_text(encoding="utf-8"))["package"]
    if any(pkg["name"] in {"swisseph", "kerykeion", "pyswisseph"} for pkg in locked):
        raise RuntimeError("检测到禁用依赖")
    execute(root, "git", "diff", "--quiet", BASE, "--", "PROGRESS.md", "pyproject.toml",
            "uv.lock", ".github")
    if output(root, sys.executable, "scripts/check_progress.py") != "done":
        raise RuntimeError("25/25 验收状态异常")


def verify(root):
    execute(root, "uv", "sync", "--locked")
    execute(root, "uv", "run", "pytest", "-v")
    pure = output(root, "uv", "run", "python", "-c",
                  'import sysconfig;print(sysconfig.get_path("purelib"))')
    host = dict(os.environ, PYTHONPATH=os.pathsep.join([str(root), pure]),
                PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTHONIOENCODING="utf-8")
    execute(root, sys.executable, "-m", "pytest", "checks", "-q", env=host)
    execute(root, sys.executable, "checks/pixel_e2e.py", env=host)
    audit(root)
    execute(root, "git", "diff", "--cached", "--check")


def run_job(remote, pause):
    if pause.exists():
        return "paused"
    with TemporaryDirectory(prefix="pixel-iteration-") as directory:
        root = Path(directory)
        execute(root, "git", "clone", "--quiet", "--single-branch", "--branch", BRANCH,
                "--", remote, ".")
        path = root / "ITERATION_BACKLOG.md"
        initial = path.read_text(encoding="utf-8")
        execute(root, "git", "status", "--short", "--branch")
        execute(root, "git", "log", "-n", "5", "--oneline")
        if not pending(initial):
            return "done"
        head = git(root, "rev-parse", "HEAD")
        execute(root, "git", "merge-base", "--is-ancestor", BASE, head)
        execute(root, "uv", "sync", "--locked")
        pure = output(root, "uv", "run", "python", "-c",
                      'import sysconfig;print(sysconfig.get_path("purelib"))')
        instruction = TASK + f"\n宿主解释器为 {sys.executable}，运行宿主验收时设置 PYTHONPATH 为 {root}:{pure}。"
        with subprocess.Popen(
            ["codex", "exec", "--ephemeral", "-s", "workspace-write", "--color", "never", "-"],
            cwd=root, encoding="utf-8", stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, start_new_session=True,
        ) as proc:
            try:
                response, _ = proc.communicate(instruction, timeout=8400)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
                return "timeout"
        if proc.returncode:
            if quota(response):
                pause.write_text("quota\n", encoding="utf-8")
                return "quota"
            raise RuntimeError("Codex 调用失败，未推送")
        if git(root, "rev-parse", "HEAD") != head or git(root, "branch", "--show-current") != BRANCH:
            raise RuntimeError("分支或历史变更，拒绝提交")
        if not git(root, "status", "--porcelain"):
            return "unchanged"
        execute(root, "git", "add", "-A")
        files = git(root, "diff", "--cached", "--name-only", "--no-renames", "-z").strip("\0").split("\0")
        if not all(map(allowed, files)):
            raise RuntimeError("有受保护文件变动，拒绝提交")
        if (path.name not in files or not any(not f.endswith(".md") for f in files)
                or not any(f.startswith("tests/") for f in files)):
            raise RuntimeError("缺少迭代记录、实现或测试")
        tree = git(root, "write-tree")
        verify(root)
        if (git(root, "write-tree") != tree or git(root, "diff", "--name-only")
                or git(root, "ls-files", "--others", "--exclude-standard")):
            raise RuntimeError("验收中出现额外改动，拒绝提交")
        execute(root, "git", "-c", "user.name=Pixel Iteration", "-c",
                "user.email=pixel@localhost.invalid", "commit", "-m", "feat: verified pixel UI iteration")
        execute(root, "git", "push", remote, "HEAD:refs/heads/" + BRANCH)
        return "pushed"


def main():
    parser = argparse.ArgumentParser(description="像素迭代调度，仅用于独立 POSIX 主机")
    group = parser.add_mutually_exclusive_group(required=True)
    for name in ("install", "uninstall", "print-cron", "run", "resume", "verify"):
        group.add_argument("--"+name, action="store_true")
    args = parser.parse_args()
    if args.verify:
        verify(ROOT)
        return
    if args.print_cron or args.install or args.uninstall:
        current = ""
        if not args.print_cron:
            result = subprocess.run(["crontab", "-l"], capture_output=True, encoding="utf-8",
                                    env=dict(os.environ, LC_ALL="C"))
            if result.returncode and "no crontab for" not in result.stderr:
                raise RuntimeError("无法读取用户 crontab，未修改")
            current = result.stdout
        entry = edit_crontab(current, ROOT, sys.executable, os.environ["PATH"], args.uninstall)
        if args.print_cron:
            print(entry, end="")
        elif current != entry:
            execute(ROOT, "crontab", "-", input=entry)
        return

    import fcntl
    state = Path(git(ROOT, "rev-parse", "--absolute-git-dir"))
    with (state / "pixel.lock").open("a", encoding="utf-8") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("上一轮仍在执行")
            return
        pause = state / "pixel.paused"
        if args.resume:
            pause.unlink(missing_ok=True)
        else:
            print(run_job(git(ROOT, "remote", "get-url", "origin"), pause))


if __name__ == "__main__":
    main()
