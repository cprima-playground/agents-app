#!/usr/bin/env python
"""
GitHub Pages publishing script.

Publishes staged content to GitHub Pages by:
1. Cloning the target branch into a temporary directory
2. Deleting existing content under pages_dir
3. Copying staged files from staging_dir
4. Committing and pushing changes

Usage:
    python tools/publish/github_pages.py --channel <channel-id>
    python tools/publish/github_pages.py --channel my-gh-pages --dry-run
"""

import argparse
import logging
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# Add src to path to import agents_pub
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'src'))

from agents_pub.channels import load_channel, load_schedule

logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s: %(message)s'
)
logger = logging.getLogger(__name__)


def run_command(cmd: list[str], cwd: Path = None, check: bool = True) -> subprocess.CompletedProcess:
    """
    Run a shell command and return the result.

    Args:
        cmd: Command and arguments as list
        cwd: Working directory for command
        check: Raise exception on non-zero exit code

    Returns:
        CompletedProcess instance
    """
    logger.debug(f"Running: {' '.join(cmd)}")
    result = subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False
    )

    if result.returncode != 0 and check:
        logger.error(f"Command failed: {' '.join(cmd)}")
        logger.error(f"stdout: {result.stdout}")
        logger.error(f"stderr: {result.stderr}")
        raise subprocess.CalledProcessError(result.returncode, cmd, result.stdout, result.stderr)

    return result


def publish(channel_id: str, dry_run: bool = False) -> None:
    """
    Publish staged content to GitHub Pages.

    Args:
        channel_id: The channel identifier from catalog.yaml
        dry_run: If True, preview actions without executing

    Raises:
        RuntimeError: If staging directory is missing or commands fail
        ValueError: If channel not found or invalid type
    """
    logger.info(f"Loading channel: {channel_id}")

    try:
        channel = load_channel(channel_id)
    except FileNotFoundError as e:
        logger.error(f"Channel catalog not found: {e}")
        logger.error("Run this script from the project root directory")
        sys.exit(1)
    except ValueError as e:
        logger.error(f"Channel error: {e}")
        sys.exit(1)

    if channel.type != "github-pages":
        logger.error(f"Channel '{channel_id}' is type '{channel.type}', not 'github-pages'")
        sys.exit(1)

    meta = channel.metadata
    repo = meta.repo
    branch = meta.branch
    pages_dir = meta.pages_dir

    logger.info(f"Channel: {channel.label}")
    logger.info(f"Repo: {repo}")
    logger.info(f"Branch: {branch}")
    logger.info(f"Pages dir: {pages_dir}")

    # Load schedule to find what to publish
    try:
        schedule = load_schedule()
    except FileNotFoundError:
        logger.error("Publication schedule not found")
        logger.error("Create data/channels/schedule.yaml first")
        sys.exit(1)

    # Get entries for this channel with status "in-progress"
    entries = [e for e in schedule.entries if e.channel == channel_id and e.status == "in-progress"]

    if not entries:
        logger.warning(f"No entries with status 'in-progress' found for channel '{channel_id}'")
        logger.info("Add entries to the schedule with: agents-pub publish schedule")
        sys.exit(0)

    logger.info(f"\nFound {len(entries)} entry/entries to publish:")
    for entry in entries:
        logger.info(f"  - {entry.publication_id} ({entry.transcript_source})")

    # Validate all source directories exist
    missing_sources = []
    for entry in entries:
        if not entry.transcript_source:
            missing_sources.append(f"{entry.publication_id}: No transcript_source specified")
            continue
        source_path = Path(entry.transcript_source)
        if not source_path.exists():
            missing_sources.append(f"{entry.publication_id}: {source_path} not found")

    if missing_sources:
        logger.error("\nMissing source directories:")
        for msg in missing_sources:
            logger.error(f"  - {msg}")
        sys.exit(1)

    if dry_run:
        logger.info("\n=== DRY RUN MODE ===")
        logger.info("Would perform the following actions:")
        logger.info(f"1. Clone {repo} (branch: {branch})")
        logger.info(f"2. For each entry:")
        for entry in entries:
            logger.info(f"   - Copy {entry.transcript_source} → {pages_dir}/{entry.publication_id}/")
        logger.info(f"3. Commit changes with message: 'Publish {len(entries)} entry/entries to {channel_id}'")
        logger.info(f"4. Push to {branch}")
        logger.info(f"5. Mark entries as 'shipped' in schedule")
        logger.info("\nNo changes were made.")
        return

    # Check gh auth
    logger.info("\nVerifying GitHub CLI authentication...")
    try:
        run_command(["gh", "auth", "status"])
        logger.info("✓ GitHub CLI authenticated")
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        logger.error("GitHub CLI not authenticated or not installed")
        logger.error("Run 'gh auth login' to authenticate")
        sys.exit(1)

    # Create temporary directory and clone
    with tempfile.TemporaryDirectory() as tmp:
        worktree = Path(tmp) / "pages"
        logger.info(f"\nCloning {repo}...")

        # First, try to clone with the specific branch
        clone_result = run_command([
            "git", "clone",
            "--depth", "1",
            "-b", branch,
            f"git@github.com:{repo}.git",
            str(worktree)
        ], check=False)

        if clone_result.returncode != 0:
            # Branch doesn't exist - clone default branch and create orphan branch
            logger.info(f"Branch {branch} doesn't exist, creating it...")

            # Clone default branch
            try:
                run_command([
                    "git", "clone",
                    "--depth", "1",
                    f"git@github.com:{repo}.git",
                    str(worktree)
                ])
            except subprocess.CalledProcessError:
                logger.error(f"Failed to clone repository. Make sure:")
                logger.error(f"  - Repository {repo} exists")
                logger.error(f"  - You have SSH access (git@github.com)")
                sys.exit(1)

            # Create orphan branch (fresh branch with no history)
            logger.info(f"Creating orphan branch {branch}...")
            run_command(["git", "-C", str(worktree), "checkout", "--orphan", branch])

            # Remove all files from git index
            run_command(["git", "-C", str(worktree), "rm", "-rf", "."], check=False)

            # Remove all files from working directory
            for item in worktree.iterdir():
                if item.name != '.git':
                    if item.is_dir():
                        shutil.rmtree(item)
                    else:
                        item.unlink()

            logger.info(f"✓ Orphan branch {branch} created")
        else:
            logger.info(f"✓ Repository cloned (branch: {branch})")

        # Ensure pages_dir exists
        pages_target = worktree / pages_dir
        pages_target.mkdir(parents=True, exist_ok=True)

        # Copy each scheduled entry
        logger.info(f"\nCopying scheduled entries...")
        for entry in entries:
            source = Path(entry.transcript_source)
            destination = pages_target / entry.publication_id

            # Remove existing publication if it exists
            if destination.exists():
                logger.info(f"  Updating {entry.publication_id}...")
                shutil.rmtree(destination)
            else:
                logger.info(f"  Adding {entry.publication_id}...")

            # Copy the entire transcript directory
            shutil.copytree(source, destination)

        logger.info("✓ All entries copied")

        # Git add
        logger.info("\nStaging changes...")
        run_command(["git", "-C", str(worktree), "add", pages_dir])
        logger.info("✓ Changes staged")

        # Check if there are changes to commit
        result = run_command(
            ["git", "-C", str(worktree), "status", "--porcelain"],
            check=False
        )

        if not result.stdout.strip():
            logger.info("\n⚠ No changes to commit (content is identical)")
            return

        # Commit
        entry_names = ', '.join([e.publication_id for e in entries])
        commit_message = f"Publish {len(entries)} entry/entries to {channel_id}\n\n{entry_names}"
        logger.info(f"\nCommitting changes...")
        run_command([
            "git", "-C", str(worktree),
            "commit", "-m", commit_message
        ])
        logger.info("✓ Changes committed")

        # Push (with --set-upstream for new branches)
        logger.info(f"\nPushing to {branch}...")
        push_result = run_command(
            ["git", "-C", str(worktree), "push"],
            check=False
        )

        if push_result.returncode != 0:
            # Try with --set-upstream for new branches
            logger.info("Setting upstream branch...")
            run_command([
                "git", "-C", str(worktree),
                "push", "--set-upstream", "origin", branch
            ])

        logger.info("✓ Changes pushed")

    # Update schedule entries to "shipped"
    logger.info("\n✓ Publication complete!")
    logger.info(f"Updating schedule entries to 'shipped'...")

    from datetime import datetime, timezone
    from agents_pub.channels import save_schedule

    timestamp = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
    for entry in entries:
        entry.status = "shipped"
        entry.published_at = timestamp

    save_schedule(schedule)
    logger.info("✓ Schedule updated")

    logger.info(f"\nCheck repository settings to confirm deployment:")
    logger.info(f"  https://github.com/{repo}/settings/pages")
    logger.info(f"\nPublished entries:")
    for entry in entries:
        logger.info(f"  - {entry.publication_id}")


def main() -> None:
    """Main entry point for CLI."""
    parser = argparse.ArgumentParser(
        description="Publish GitHub Pages channel",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python tools/publish/github_pages.py --channel my-gh-pages
  python tools/publish/github_pages.py --channel my-gh-pages --dry-run
  python tools/publish/github_pages.py --channel my-gh-pages --verbose
        """
    )
    parser.add_argument(
        "--channel",
        required=True,
        help="Channel identifier from catalog.yaml"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview actions without executing"
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose logging"
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    try:
        publish(args.channel, dry_run=args.dry_run)
    except KeyboardInterrupt:
        logger.info("\n\nOperation cancelled by user")
        sys.exit(130)
    except Exception as e:
        logger.error(f"\nUnexpected error: {e}", exc_info=args.verbose)
        sys.exit(1)


if __name__ == "__main__":
    main()
