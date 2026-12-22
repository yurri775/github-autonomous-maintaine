"""Publish the reviewed Guardloop rule from an opted-in Guardloop workflow."""

import base64
import json
import os
import subprocess

from maintainer import TARGET, api, audit, eligible, propose

BRANCH = "maintainer/guardloop-powershell"
COMMIT = "docs: add a PowerShell quick start"
BODY = """## Problème

Le démarrage local suppose un shell POSIX. Cette proposition ajoute les
commandes PowerShell équivalentes dans README.md.

## Validation et limites

Le mainteneur a reconstruit le patch autorisé, vérifié son application et son
idempotence. La démonstration Windows reste à lancer pendant la revue.
Le patch modifie un seul fichier Markdown. Aucun test applicatif n'est
présenté comme exécuté par ce job.

## Validation humaine et retour arrière

Vérifier la procédure sur Windows, puis décider de la fusion. Fermer cette
PR pour rejeter la proposition, ou effectuer un revert du commit après fusion.
Proposition générée par github-autonomous-maintainer.
"""


def gh(path, method="GET", data=None):
    command = ["gh", "api", "--method", method, path]
    if data is not None:
        command.extend(["--input", "-"])
    result = subprocess.run(
        command, input=json.dumps(data) if data is not None else None,
        text=True, capture_output=True, timeout=30,
    )
    if result.returncode:
        raise RuntimeError(f"GitHub CLI failed during {method}")
    return json.loads(result.stdout)


def publish(expected, read=api, write=gh):
    report, patch = audit(TARGET, read)
    if report["status"] != "proposal" or not patch or report["revision"] != expected:
        raise ValueError("No current validated proposal for this revision")
    endpoint = f"/repos/{TARGET}"
    meta = read(endpoint)
    if not eligible(meta, TARGET) or meta["default_branch"] == BRANCH:
        raise ValueError("Repository is ineligible for publication")
    branches = write(f"{endpoint}/git/matching-refs/heads/{BRANCH}")
    if branches:
        return None
    blob = read(f"{endpoint}/contents/README.md?ref={expected}")
    updated = propose(TARGET, base64.b64decode(blob["content"]).decode("utf-8"))
    if updated is None:
        raise ValueError("No approved change")
    write(f"{endpoint}/git/refs", "POST", {"ref": f"refs/heads/{BRANCH}", "sha": expected})
    write(f"{endpoint}/contents/README.md", "PUT", {
        "message": COMMIT, "branch": BRANCH, "sha": blob["sha"],
        "content": base64.b64encode(updated.encode()).decode(),
    })
    return write(f"{endpoint}/pulls", "POST", {
        "title": COMMIT, "head": BRANCH, "base": meta["default_branch"],
        "draft": True, "body": BODY,
    })["html_url"]


def publication_allowed(repository, event):
    return repository == TARGET and event in {"workflow_dispatch", "schedule"}


if __name__ == "__main__":
    if not publication_allowed(os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GITHUB_EVENT_NAME")):
        raise SystemExit("Publication requires a manual or scheduled workflow in guardloop")
    url = publish(os.environ["EXPECTED_REVISION"], read=gh)
    print(url or "Proposal branch already exists. No new pull request was created.")
