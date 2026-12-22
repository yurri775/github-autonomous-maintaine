"""Read-only portfolio scheduler and a bounded documentation proposal."""

import argparse
import base64
import difflib
import html
import json
import os
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OWNER = "yurri775"
TARGET = f"{OWNER}/guardloop"
RULE = "guardloop-powershell"
ANCHOR = "The offline example replays"
QUICKSTART = (
    "On Windows with PowerShell, create the environment and call its Python "
    "directly.\n\n"
    "```powershell\n"
    "py -m venv .venv\n"
    ".\\.venv\\Scripts\\python.exe -m pip install -e '.[dev]'\n"
    ".\\.venv\\Scripts\\python.exe examples/lesson_slides.py\n"
    ".\\.venv\\Scripts\\python.exe -m pytest\n"
    "```\n\n"
)


class APIError(RuntimeError):
    def __init__(self, status, quota=False):
        super().__init__(f"GitHub HTTP {status}")
        self.status = status
        self.quota = quota


def api(path):
    request = urllib.request.Request(
        "https://api.github.com" + path,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "portfolio-maintainer"},
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("GitHub response exceeds the read limit")
            return json.loads(body)
        except urllib.error.HTTPError as error:
            quota = error.code == 429 or (
                error.code == 403
                and (error.headers.get("X-RateLimit-Remaining") == "0" or error.headers.get("Retry-After"))
            )
            error.close()
            if quota or error.code < 500 or attempt == 2:
                raise APIError(error.code, bool(quota)) from None
        except (urllib.error.URLError, TimeoutError):
            if attempt == 2:
                raise RuntimeError("GitHub is temporarily unavailable") from None
        time.sleep(2**attempt)


def registry():
    names = json.loads((ROOT / "config/repositories.json").read_text(encoding="utf-8"))
    if not names or len(set(names)) != len(names) or any(
        not name.startswith(OWNER + "/") for name in names
    ):
        raise ValueError("Invalid repository registry")
    return names


def eligible(repo, requested):
    return (
        repo.get("full_name") == requested
        and repo.get("visibility") == "public"
        and not any(repo.get(flag, True) for flag in ("private", "archived", "fork", "disabled"))
    )


def discover(read):
    found = []
    for page in range(1, 4):
        batch = read(f"/users/{OWNER}/repos?type=owner&per_page=100&page={page}")
        found.extend(repo["full_name"] for repo in batch if eligible(repo, repo["full_name"]))
        if len(batch) < 100:
            return sorted(found)
    raise ValueError("Discovery exceeded its page budget")


def scheduled_target(names, now, hours):
    # Each slot has a distinct target until the registry completes a rotation.
    return names[int(now) // (hours * 3600) % len(names)]


def load_state(path):
    if path is None or not path.is_file():
        return {"failures": 0, "last_attempt": {}}
    if path.stat().st_size > 32_768:
        raise ValueError("Invalid saved state size")
    obj = json.loads(path.read_text(encoding="utf-8"))
    failures, attempts = obj["failures"], obj["last_attempt"]
    if type(failures) is not int or failures < 0 or not isinstance(attempts, dict) or any(
        name not in registry() or type(when) is not int or when < 0 for name, when in attempts.items()
    ):
        raise ValueError("Invalid saved state")
    return obj


def propose(name, readme):
    if (
        name != TARGET
        or readme.count(ANCHOR) != 1
        or "python -m venv .venv" not in readme
        or "powershell" in readme.casefold()
        or not readme.endswith("\n")
    ):
        return None
    return readme.replace(ANCHOR, QUICKSTART + ANCHOR, 1)


def patch_for(before, after):
    if after != propose(TARGET, before):
        raise ValueError("Proposal differs from the reviewed rule")
    return "".join(difflib.unified_diff(
        before.splitlines(keepends=True),
        after.splitlines(keepends=True),
        fromfile="a/README.md",
        tofile="b/README.md",
    ))


def check_patch(before, patch, after):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "README.md"
        path.write_bytes(before.encode())
        git = shutil.which("git")
        if git is None:
            raise RuntimeError("Git is required for patch validation")
        env = {
            key: value for key, value in os.environ.items()
            if key in {"PATH", "SystemRoot", "SYSTEMROOT", "WINDIR", "TMP", "TEMP"}
        }
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        subprocess.run(
            [git, "apply", "--whitespace=error"],
            cwd=folder, env=env, input=patch.encode(),
            check=True, timeout=10, capture_output=True,
        )
        if path.read_bytes() != after.encode() or propose(TARGET, after) is not None:
            raise ValueError("Patch validation failed")


def audit(name, read=api):
    report = {"repository": name, "status": "audited", "checks": []}
    endpoint = f"/repos/{name}"
    meta = read(endpoint)
    if not eligible(meta, name):
        return {**report, "status": "excluded"}, None
    branch = urllib.parse.quote(meta["default_branch"], safe="")
    revision = read(f"{endpoint}/commits/{branch}")["sha"]
    if len(revision) != 40 or any(char not in "0123456789abcdef" for char in revision):
        raise ValueError("Unexpected revision")
    report["revision"] = revision
    pulls = read(f"{endpoint}/pulls?state=open&per_page=3")
    report["open_pull_requests_lower_bound"] = len(pulls)
    if len(pulls) >= 3 or any(
        pr["head"]["ref"].startswith("maintainer/") for pr in pulls
    ):
        return {**report, "status": "cooldown"}, None
    tree = read(f"{endpoint}/git/trees/{revision}?recursive=1")
    if tree.get("truncated"):
        raise ValueError("Repository tree exceeded the audit limit")
    paths = {item["path"] for item in tree["tree"]}
    report["signals"] = {
        "readme": "README.md" in paths,
        "workflow": any(path.startswith(".github/workflows/") for path in paths),
        "test_files": any(path.startswith(("test/", "tests/")) for path in paths),
        "dependency_manifest": bool(paths & {"pyproject.toml", "requirements.txt", "package.json"}),
    }
    if name != TARGET or not report["signals"]["readme"]:
        return report, None
    blob = read(f"{endpoint}/contents/README.md?ref={revision}")
    if blob["encoding"] != "base64" or blob["size"] > 65_536:
        raise ValueError("README exceeds the proposal limits")
    before = base64.b64decode(blob["content"]).decode("utf-8")
    after = propose(name, before)
    if after is None:
        return report, None
    patch = patch_for(before, after)
    check_patch(before, patch, after)
    report.update(
        status="proposal",
        finding={"priority": "P3", "rule": RULE, "path": "README.md"},
        checks=["exact approved change", "git apply with strict whitespace", "idempotence"],
    )
    return report, patch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", choices=registry())
    parser.add_argument("--hours", type=int, choices=(4, 6), default=6)
    parser.add_argument("--output", type=Path, default=Path("out"))
    parser.add_argument("--discover", action="store_true")
    parser.add_argument("--state", type=Path)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    start = time.time()
    target = args.repository or scheduled_target(registry(), start, args.hours)
    args.output.mkdir(parents=True, exist_ok=True)
    patch_file = args.output / "proposal.patch"
    patch_file.unlink(missing_ok=True)
    patch = None
    state = load_state(args.state)
    try:
        if args.resume:
            state["failures"] = 0
        previous = state["last_attempt"].get(target, 0)
        if state["failures"] >= 3:
            report = {"repository": target, "status": "paused", "reason": "consecutive errors"}
        elif not args.resume and start - previous < args.hours * 3600:
            report = {"repository": target, "status": "cooldown", "reason": "recent attempt"}
        else:
            state["last_attempt"][target] = int(start)
            report, patch = audit(target)
            if args.discover:
                report["unapproved_public_repositories"] = sorted(set(discover(api)) - set(registry()))
            state["failures"] = 0
    except APIError as error:
        report = {"repository": target, "status": "paused" if error.quota else "error",
                  "error": str(error)}
        patch = None
        state["failures"] = 3 if error.quota else state["failures"] + 1
    except (ValueError, RuntimeError, subprocess.SubprocessError) as error:
        report = {"repository": target, "status": "error", "error": type(error).__name__}
        patch = None
        state["failures"] += 1
    report.update(
        timestamp_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(start)),
        next_theoretical_utc=time.strftime(
            "%Y-%m-%dT%H:%M:%SZ",
            time.gmtime(((int(start) - 17 * 60) // (args.hours * 3600) + 1)
                        * args.hours * 3600 + 17 * 60),
        ),
        duration_seconds=round(time.time() - start, 3),
    )
    if patch:
        patch_file.write_bytes(patch.encode())
    result = json.dumps(report, indent=2, ensure_ascii=False)
    (args.output / "report.json").write_text(result + "\n", encoding="utf-8")
    (args.output / "state.json").write_text(json.dumps(state) + "\n", encoding="utf-8")
    (args.output / "index.html").write_text(
        "<!doctype html><meta charset=utf-8><title>Maintainer</title>"
        "<h1>Dernière exécution du mainteneur</h1><pre>" + html.escape(result) + "</pre>",
        encoding="utf-8",
    )
    print(result)
    return int(report["status"] == "error")


if __name__ == "__main__":
    raise SystemExit(main())
