#!/usr/bin/env python3
"""
Convenience script for fetching YouTube video transcripts.

Usage:
    python fetch_transcript.py VIDEO_ID_OR_URL

Examples:
    python fetch_transcript.py HQQavvdrAA0
    python fetch_transcript.py "https://www.youtube.com/watch?v=HQQavvdrAA0"
    python fetch_transcript.py "https://youtu.be/HQQavvdrAA0"

The script will:
1. Detect if input is a YouTube URL or video ID
2. Prompt for a folder name (which will be slugified)
   - If no name provided, uses the video title automatically
3. Download subtitle and extract to markdown
4. Save to workspace/transcripts/{folder-name}/original.srt and original.md
"""

import json
import re
import subprocess
import sys
from pathlib import Path

# Import hash generation function from subxx
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'vendor' / 'cprima' / 'subxx-gist'))
from subxx import generate_file_hash


def slugify(text):
    """Convert text to a slug (lowercase, hyphens, no special chars)."""
    # Convert to lowercase
    text = text.lower()
    # Replace spaces and underscores with hyphens
    text = re.sub(r'[\s_]+', '-', text)
    # Remove any character that's not alphanumeric or hyphen
    text = re.sub(r'[^a-z0-9-]', '', text)
    # Remove multiple consecutive hyphens
    text = re.sub(r'-+', '-', text)
    # Remove leading/trailing hyphens
    text = text.strip('-')
    return text


def extract_video_id(input_str):
    """
    Extract YouTube video ID from URL or return the input if it's already an ID.

    Supports formats:
    - https://www.youtube.com/watch?v=VIDEO_ID
    - https://youtu.be/VIDEO_ID
    - VIDEO_ID (bare ID)
    """
    # Pattern for YouTube URLs
    patterns = [
        r'(?:youtube\.com\/watch\?v=|youtu\.be\/)([a-zA-Z0-9_-]{11})',  # Standard and short URLs
        r'^([a-zA-Z0-9_-]{11})$'  # Bare video ID (11 characters)
    ]

    for pattern in patterns:
        match = re.search(pattern, input_str)
        if match:
            return match.group(1)

    return None


def get_video_metadata(youtube_url):
    """
    Fetch full video metadata using yt-dlp from subxx venv.

    Returns:
        dict: Video metadata, or None if failed
    """
    try:
        # Get repo root and construct path to yt-dlp in subxx venv
        repo_root = Path(__file__).resolve().parent.parent.parent
        if sys.platform == "win32":
            yt_dlp_path = repo_root / "vendor" / "cprima" / "subxx-gist" / ".venv" / "Scripts" / "yt-dlp.exe"
        else:
            yt_dlp_path = repo_root / "vendor" / "cprima" / "subxx-gist" / ".venv" / "bin" / "yt-dlp"

        # Use yt-dlp from subxx venv to get video info
        result = subprocess.run(
            [str(yt_dlp_path), "--dump-json", "--no-playlist", youtube_url],
            capture_output=True,
            text=True,
            check=True,
            timeout=30
        )

        # Parse JSON output (yt-dlp might output warnings before JSON, so find the JSON line)
        for line in result.stdout.splitlines():
            if line.strip().startswith('{'):
                video_info = json.loads(line)
                return video_info

        return None

    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, json.JSONDecodeError, KeyError) as e:
        print(f"Warning: Could not fetch video metadata: {e}", file=sys.stderr)
        return None


def main():
    if len(sys.argv) != 2:
        print("Error: Missing argument")
        print()
        print("Usage: python fetch_transcript.py VIDEO_ID_OR_URL")
        print()
        print("Examples:")
        print("  python fetch_transcript.py HQQavvdrAA0")
        print('  python fetch_transcript.py "https://www.youtube.com/watch?v=HQQavvdrAA0"')
        sys.exit(1)

    input_arg = sys.argv[1]

    # Extract video ID
    video_id = extract_video_id(input_arg)

    if not video_id:
        print(f"Error: Could not extract video ID from: {input_arg}")
        print("Please provide a valid YouTube URL or video ID")
        sys.exit(1)

    print(f"Video ID: {video_id}")

    # Construct YouTube URL
    youtube_url = f"https://www.youtube.com/watch?v={video_id}"

    # Fetch video metadata
    print("Fetching video info...")
    video_metadata = get_video_metadata(youtube_url)

    video_title = None
    if video_metadata:
        video_title = video_metadata.get("title")
        print(f"Video title: {video_title}")
    print()

    # Prompt for folder name
    try:
        if video_title:
            folder_name = input(f"Enter folder name (or press Enter to use video title): ").strip()
        else:
            folder_name = input("Enter folder name: ").strip()
    except (KeyboardInterrupt, EOFError):
        print("\nCancelled by user")
        sys.exit(0)

    # Use video title if no input provided
    if not folder_name:
        if video_title:
            folder_name = video_title
            print(f"Using video title: {folder_name}")
        else:
            print("Error: Folder name cannot be empty and video title is not available")
            sys.exit(1)

    # Slugify the folder name
    slugified = slugify(folder_name)

    if not slugified:
        print("Error: Folder name resulted in empty slug after sanitization")
        sys.exit(1)

    print(f"Slugified folder name: {slugified}")
    print()

    # Get repo root (script is in tools/research/, repo root is 2 levels up)
    repo_root = Path(__file__).resolve().parent.parent.parent

    # Setup paths
    subxx_dir = repo_root / "vendor" / "cprima" / "subxx-gist"
    output_dir = repo_root / "workspace" / "transcripts"
    folder_path = output_dir / slugified

    # Generate file hash for unique filenames
    file_hash = generate_file_hash(video_id)
    print(f"Generated file hash: {file_hash}")

    # Save metadata to JSON file if we have it
    if video_metadata:
        metadata_file = folder_path / f"metadata-{file_hash}.json"
        # Create folder if it doesn't exist (for metadata save)
        folder_path.mkdir(parents=True, exist_ok=True)
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(video_metadata, f, indent=2, ensure_ascii=False)
        print(f"Saved metadata to: {metadata_file}")

    # Download thumbnails first
    print("Downloading thumbnails...")
    try:
        # Use yt-dlp from subxx venv
        if sys.platform == "win32":
            yt_dlp_path = repo_root / "vendor" / "cprima" / "subxx-gist" / ".venv" / "Scripts" / "yt-dlp.exe"
        else:
            yt_dlp_path = repo_root / "vendor" / "cprima" / "subxx-gist" / ".venv" / "bin" / "yt-dlp"

        thumbnail_cmd = [
            str(yt_dlp_path),
            "--write-thumbnail",
            "--skip-download",
            "--convert-thumbnails", "jpg",
            "-o", str(folder_path / f"thumbnail-{file_hash}.%(ext)s"),
            youtube_url
        ]
        subprocess.run(thumbnail_cmd, check=True, cwd=str(repo_root), capture_output=True)
        print("[OK] Thumbnail downloaded")
    except subprocess.CalledProcessError as e:
        print("[WARN] Thumbnail download failed (continuing anyway)")

    # Download and extract subtitles (with 5-minute timestamp markers)
    # Use uv run --directory to run subxx in its own environment
    cmd = [
        "uv", "run", "--directory", str(subxx_dir),
        "subxx", "subs", youtube_url,
        "--langs", "en",
        "--md",
        "--timestamps", "300",  # 5-minute intervals
        "--output-dir", str(output_dir),
        "--output-folder", slugified,
        "--force"
    ]

    print("Running command:")
    print(" ".join(cmd))
    print()

    # Run the command
    try:
        result = subprocess.run(cmd, check=True, cwd=str(repo_root))

        # Show success message
        output_path = output_dir / slugified
        print()
        print("=" * 60)
        print("Success!")
        print(f"Transcript saved to: {output_path}")
        print(f"  - metadata-{file_hash}.json (video metadata)")
        print(f"  - thumbnail-{file_hash}.jpg (video thumbnail)")
        print(f"  - original-{file_hash}.srt (subtitle file)")
        print(f"  - transcript-{file_hash}.md (formatted transcript)")
        print(f"  - transcript-{file_hash}.json (structured data)")
        print("=" * 60)

        sys.exit(0)

    except subprocess.CalledProcessError as e:
        print()
        print(f"Error: Command failed with exit code {e.returncode}")
        sys.exit(e.returncode)
    except KeyboardInterrupt:
        print("\nCancelled by user")
        sys.exit(130)


if __name__ == "__main__":
    main()
