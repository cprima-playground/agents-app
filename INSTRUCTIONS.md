## Developer Instructions: GitHub Pages Publishing Channel

This repository treats GitHub Pages deployments as first-class publication channels. Follow the steps below to set up new channels, stage artifacts, and push updates with the `gh` CLI.

### 1. Define the Channel Metadata

1. Add or update `data/channels/catalog.yaml`.
2. Each channel entry should follow this schema:
   ```yaml
   - id: <slug>
     label: "<human readable name>"
     type: github-pages
     owner: <github-org-or-user>
     metadata:
       repo: <org>/<repo>
       branch: gh-pages
       pages_dir: docs
       staging_dir: build/docs
   ```
3. Keep `id` unique; you will use it in CLI calls.
4. `staging_dir` must contain the rendered site (HTML, CSS, assets).

### 2. Stage GitHub Pages Artifacts

1. Run the documentation pipeline for the channel (for example `uv run agents-pub build pages ...`).
2. Confirm the HTML lands in the configured `staging_dir`.
3. Manually check the output by opening the generated `index.html` before publishing.





  ### 2. Channel catalogue / calendar

  Maintain a structured log of past and planned drops. Choose whatever format fits your workflow—YAML, JSON, or even a lightweight SQLite
  table. Example in YAML:

  # data/channels/schedule.yaml
  entries:
    - channel: cprima-forge
      status: shipped
      publication_id: cli-manifest-0.1.0
      summary_path: workspace/summaries/cli-manifest-0.1.0.json
      published_at: 2024-06-18T10:15:00Z
      notes: “Added manifest CLI scaffolding”

    - channel: dhl-ms-teams-channel-FOOBAR
      status: planned
      window_start: 2024-07-01T09:00:00Z
      window_end: 2024-07-01T10:00:00Z
      transcript_source: workspace/transcripts/foo-bar-weekly
      persona_ids: [“manager”, “developer”]

  This becomes your “catalogue”:

  - status ∈ { planned, in-progress, shipped, cancelled }
  - publication_id ties back to your summary JSON / doc bundle
  - notes captures manual context (links, feedback)

  ———

  ### 3. CLI integration

  Expose the catalogue through the CLI to make it part of daily operations:

  - agents-pub config channels → list channel IDs, types, owners
  - agents-pub publish status → show upcoming / shipped entries
  - agents-pub publish schedule --channel dhl-ms-teams-channel-FOOBAR --window-start … → add a plan entry
  Under the hood, you’d load the YAML files with a helper module (agents_pub.channels.catalog) that gives you:

  class Channel(BaseModel):
      id: str
      type: Literal["github","teams","viva"]
      …

  class ChannelSchedule(BaseModel):
      channel: str
      status: Literal["planned","shipped","cancelled","in-progress"]
      …

  Validators ensure channel references match the catalog.yaml definitions.








### 3. Publishing Script Workflow

1. Verify GitHub CLI authentication:
   ```bash
   gh auth status
   ```
   If not authenticated, run `gh auth login`.
2. Publish the channel:
   ```bash
   uv run python tools/publish/github_pages.py --channel <channel-id>
   ```
   The script does the following:
   - clones the target branch into a temporary directory
   - deletes existing content under `pages_dir`
   - copies the staged files from `staging_dir`
   - commits with message `Update Pages content (<channel-id>)`
   - pushes to the configured branch
3. After the push, monitor the repo settings (Settings > Pages) to confirm the deployment.

### 4. Adding the Script (if missing)

If `tools/publish/github_pages.py` does not exist yet, create it with this template:
```python
#!/usr/bin/env python
import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

from agents_pub.channels import load_channel  # implement this helper to read catalog.yaml


def publish(channel_id: str) -> None:
    channel = load_channel(channel_id)
    meta = channel.metadata
    repo = meta["repo"]
    branch = meta.get("branch", "gh-pages")
    pages_dir = meta.get("pages_dir", ".")
    staging = Path(meta["staging_dir"])

    if not staging.exists():
        raise RuntimeError(f"Staging dir {staging} missing; build docs first")

    subprocess.run(["gh", "auth", "status"], check=True)

    with tempfile.TemporaryDirectory() as tmp:
        worktree = Path(tmp) / "pages"
        subprocess.run(["git", "clone", "--depth", "1", "-b", branch,
                        f"git@github.com:{repo}.git", str(worktree)], check=True)

        target = worktree / pages_dir
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(staging, target)

        subprocess.run(["git", "-C", str(worktree), "add", pages_dir], check=True)
        subprocess.run(["git", "-C", str(worktree), "commit",
                        "-m", f"Update Pages content ({channel_id})"], check=True)
        subprocess.run(["git", "-C", str(worktree), "push"], check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Publish GitHub Pages channel")
    parser.add_argument("--channel", required=True, help="Channel identifier from catalog")
    args = parser.parse_args()
    publish(args.channel)


if __name__ == "__main__":
    main()
```
Ensure `load_channel` returns an object with `metadata` (dict) and `id` fields. Add unit tests around the loader to catch malformed entries.

### 5. Update Docs and Schedules

1. Log the deployment in `data/channels/schedule.yaml` with status `shipped` and timestamp.
2. Mention the channel in `AGENTS.md` or README so other contributors know it exists.
3. Optional make target:
   ```make
   publish-gh-pages:
	uv run python tools/publish/github_pages.py --channel $(CHANNEL)
   ```

### 6. Safety Checklist Before Publishing

- Staging directory contains the correct HTML/CSS assets.
- `gh auth status` returns authenticated.
- No uncommitted changes in staging assets that would be lost.
- Channel catalog and schedule are updated for traceability.

Following these steps keeps GitHub Pages deployments reproducible and consistent with the rest of the publication pipeline.
