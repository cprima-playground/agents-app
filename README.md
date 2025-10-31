# agents pub

Corporate publishing hub for editorial content workflows, featuring automated subtitle extraction and video transcript processing.

## Overview

This repository provides local utilities for managing editorial content with a focus on video transcription workflows. The primary tool is **subxx**, a subtitle fetching toolkit that downloads and processes subtitles from video URLs (YouTube, etc.).

## Quick Start

### Installation

The subxx package is included as a git submodule. Install dependencies:

```bash
# Core dependencies (download subtitles)
uv pip install -e vendor/cprima/subxx-gist

# With text extraction (recommended for full workflow)
uv pip install -e "vendor/cprima/subxx-gist[extract]"
```

### Basic Usage

```bash
# List available subtitles
uv run python vendor/cprima/subxx-gist/__main__.py list "https://www.youtube.com/watch?v=VIDEO_ID"

# Download SRT subtitle
uv run python vendor/cprima/subxx-gist/__main__.py subs "https://www.youtube.com/watch?v=VIDEO_ID" --langs en --output-dir workspace/temp

# Download and extract to Markdown (one command)
uv run python vendor/cprima/subxx-gist/__main__.py subs "https://www.youtube.com/watch?v=VIDEO_ID" --langs en --md --output-dir workspace/transcripts
```

## Workflow

### Directory Structure

```
workspace/
  ├── drafts/       - Draft content and URL lists
  ├── temp/         - Temporary SRT files
  └── transcripts/  - Extracted markdown transcripts

editorial/
  ├── assets/       - Editorial assets
  └── published/    - Published content

vendor/
  └── cprima/
      └── subxx-gist/  - Subtitle toolkit (git submodule)
```

### Typical Workflow

1. **List Subtitles**: Check available languages for a video
   ```bash
   uv run python vendor/cprima/subxx-gist/__main__.py list "https://www.youtube.com/watch?v=VIDEO_ID"
   ```

2. **Extract to Markdown**: Download and convert to markdown in one step
   ```bash
   uv run python vendor/cprima/subxx-gist/__main__.py subs "https://www.youtube.com/watch?v=VIDEO_ID" \
     --langs en \
     --md \
     --output-dir workspace/transcripts \
     --force
   ```

3. **Review & Edit**: Edit the markdown file in `workspace/transcripts/`

4. **Publish**: Move finalized content to `editorial/published/`

### Configuration

Edit `.subxx.toml` to customize defaults:

```toml
[fetch]
languages = ["en"]
format = "srt"
sanitize_filenames = true
overwrite = false

[extract]
clean_text = true
timestamps = false
output_format = "markdown"

[paths]
temp_dir = "workspace/temp"
transcript_dir = "workspace/transcripts"
```

## Features

### Subtitle Download
- **Formats**: SRT, VTT
- **Languages**: Single, multiple, or all available
- **Sources**: YouTube and other platforms supported by yt-dlp

### Text Extraction
- **Plain text** (`--txt`): Clean text without formatting
- **Markdown** (`--md`): Formatted with headings
- **PDF** (`--pdf`): Printable document format
- **Timestamps** (`--timestamps N`): Add markers every N seconds

### Batch Processing
Create `workspace/drafts/urls.txt` with one URL per line, then:

```bash
uv run python vendor/cprima/subxx-gist/__main__.py batch workspace/drafts/urls.txt
```

## Common Commands

```bash
# Extract with 5-minute timestamp markers
uv run python vendor/cprima/subxx-gist/__main__.py subs "URL" --md --timestamps 300

# Download multiple languages
uv run python vendor/cprima/subxx-gist/__main__.py subs "URL" --langs en,de,fr

# Dry run (preview without downloading)
uv run python vendor/cprima/subxx-gist/__main__.py subs "URL" --dry-run

# Skip existing files
uv run python vendor/cprima/subxx-gist/__main__.py subs "URL" --skip-existing
```

## Troubleshooting

### Missing Dependencies Error
If you see "Missing dependencies for text extraction":
```bash
uv pip install -e "vendor/cprima/subxx-gist[extract]"
```

### yt-dlp Warnings
Warnings about "nsig extraction failed" or "SABR streaming" are normal and don't affect subtitle downloading.

### File Overwrite
By default, existing files are protected. Use:
- `--force`: Overwrite without asking
- `--skip-existing`: Skip files that exist

## Repository Tools

- `tools/setup_repo.py`: GitHub repository configuration
- `.github/workflows/build-preview.yml`: CI/CD stub

## Requirements

- Python 3.12+
- uv package manager
- Git (for submodule management)

## License

CC BY 4.0 (subxx package)
