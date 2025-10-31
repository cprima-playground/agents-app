#!/usr/bin/env python3
"""
Idempotent per-repo setup for agents-pub.

Ensures:
- Repository Pages configuration (data/github/repo-settings.json)
- Issue labels (data/github/issue-config.json)
- Environment identity check (GH_HOST, GH_USER, GIT_AUTHOR_*)

Assumptions:
- Executed inside the repo folder.
- gh CLI installed and authenticated for GH_HOST.
- .env or PowerShell session defines correct identity.
"""

from __future__ import annotations
import json
import subprocess
from pathlib import Path
import os


DATA_DIR = Path("data/github")
REPO_CFG = DATA_DIR / "repo-settings.json"
ISSUE_CFG = DATA_DIR / "issue-config.json"


# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------

def sh(args: list[str], check: bool = True) -> str:
    """Run shell command and return stdout."""
    r = subprocess.run(args, text=True, capture_output=True)
    if check and r.returncode != 0:
        raise RuntimeError(r.stderr.strip() or r.stdout.strip())
    return r.stdout.strip()


def verify_env() -> None:
    """Ensure GH and Git identity are consistent before running."""
    expected = {
        "GH_HOST": "git.dhl.com",
        "GH_USER": "cg371p",
        "GIT_AUTHOR_NAME": "Christian Prior-Mamulyan",
        "GIT_AUTHOR_EMAIL": "christian.prior-mamulyan@dhl.com",
    }

    mismatches = []
    for k, exp in expected.items():
        val = os.getenv(k)
        if val != exp:
            mismatches.append(f"{k}={val!r} (expected {exp!r})")

    if mismatches:
        print("[setup] ⚠ environment mismatch detected:")
        for line in mismatches:
            print("   ", line)
        print("[setup] please correct .env or PowerShell environment before pushing commits.\n")
    else:
        print("[setup] environment OK")


def get_repo_fullname() -> str:
    """Derive owner/repo from git remote origin."""
    remote = sh(["git", "remote", "get-url", "origin"])
    remote = remote.strip()
    if remote.startswith("git@"):
        part = remote.split(":", 1)[1]
    else:
        part = remote.split("://", 1)[1].split("/", 1)[1]
    return part.removesuffix(".git")


def ensure_git_identity() -> None:
    """Ensure git local user.name and user.email match expected DHL identity."""
    expected_name = "Christian Prior-Mamulyan"
    expected_email = "christian.prior-mamulyan@dhl.com"

    # read current values
    current_name = sh(["git", "config", "--get", "user.name"], check=False)
    current_email = sh(["git", "config", "--get", "user.email"], check=False)

    if current_name != expected_name:
        sh(["git", "config", "--local", "user.name", expected_name])
        print(f"[setup] git user.name set to {expected_name}")
    else:
        print(f"[setup] git user.name already correct: {expected_name}")

    if current_email != expected_email:
        sh(["git", "config", "--local", "user.email", expected_email])
        print(f"[setup] git user.email set to {expected_email}")
    else:
        print(f"[setup] git user.email already correct: {expected_email}")


# ---------------------------------------------------------------------
# Pages configuration
# ---------------------------------------------------------------------

def ensure_pages(fullname: str, cfg: dict):
    pages = cfg.get("pages")
    if not pages or not pages.get("enabled", False):
        return

    preferred = pages.get("preferred_branch", "preview")
    fallback = pages.get("fallback_branch", "main")
    path = pages.get("path", "/")
    build_type = pages.get("build_type", "workflow")

    # determine branch
    branches_raw = sh(["gh", "api", f"repos/{fullname}/branches"])
    branches = [b["name"] for b in json.loads(branches_raw)]
    branch = preferred if preferred in branches else fallback

    # read current pages (might not exist)
    current = None
    try:
        current_raw = sh(["gh", "api", f"repos/{fullname}/pages"], check=True)
        current = json.loads(current_raw)
    except Exception:
        current = None

    needs_update = False
    if not current:
        needs_update = True
    else:
        src = current.get("source") or {}
        if src.get("branch") != branch or src.get("path") != path:
            needs_update = True
        if current.get("build_type") != build_type:
            needs_update = True

    if needs_update:
        method = "POST" if not current else "PUT"
        sh([
            "gh", "api", "-X", method, f"repos/{fullname}/pages",
            "-F", f"source[branch]={branch}",
            "-F", f"source[path]={path}",
            "-F", f"build_type={build_type}",
        ], check=False)
        print(f"[setup] pages => {branch}{path} ({build_type})")
    else:
        print("[setup] pages unchanged")


# ---------------------------------------------------------------------
# Labels configuration
# ---------------------------------------------------------------------

def ensure_labels(fullname: str, cfg: dict):
    labels = cfg.get("labels", [])
    if not labels:
        return

    existing_raw = sh(["gh", "api", f"repos/{fullname}/labels"])
    existing = {lbl["name"]: lbl for lbl in json.loads(existing_raw)}

    for item in labels:
        name = item["name"]
        desc = item.get("description", "")
        color = item.get("color", "ededed")

        if name in existing:
            sh([
                "gh", "api", "-X", "PATCH", f"repos/{fullname}/labels/{name}",
                "-f", f"name={name}",
                "-f", f"description={desc}",
                "-f", f"color={color}",
            ], check=False)
            print(f"[setup] label updated: {name}")
        else:
            sh([
                "gh", "api", "-X", "POST", f"repos/{fullname}/labels",
                "-f", f"name={name}",
                "-f", f"description={desc}",
                "-f", f"color={color}",
            ], check=False)
            print(f"[setup] label created: {name}")


# ---------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------

def main():
    verify_env()
    ensure_git_identity()
    fullname = get_repo_fullname()
    print(f"[setup] repo: {fullname}")

    repo_cfg = json.loads(REPO_CFG.read_text(encoding="utf-8")) if REPO_CFG.exists() else {}
    issue_cfg = json.loads(ISSUE_CFG.read_text(encoding="utf-8")) if ISSUE_CFG.exists() else {}

    ensure_pages(fullname, repo_cfg)
    ensure_labels(fullname, issue_cfg)

    print("[setup] done.")


if __name__ == "__main__":
    main()
