# Using subxx in agents-pub

This document explains how to use the subxx subtitle fetching tool within the agents-pub project.

## Overview

`subxx` is vendored at `vendor/cprima/subxx-gist/` and provides YouTube transcript downloading with automatic text extraction and formatting.

## Quick Reference

### Command Format

From the agents-pub root directory:

```bash
cd vendor/cprima/subxx-gist && uv run subxx <command> [options]
```

Or using `uv run --directory`:

```bash
uv run --directory vendor/cprima/subxx-gist subxx <command> [options]
```

### Common Commands

#### 1. List Available Subtitles

```bash
cd vendor/cprima/subxx-gist
uv run subxx list https://www.youtube.com/watch?v=VIDEO_ID
```

#### 2. Download Transcript with Markdown Output

```bash
cd vendor/cprima/subxx-gist
uv run subxx subs "https://www.youtube.com/watch?v=VIDEO_ID" \
  --md \
  --timestamps 300 \
  --output-dir ../../workspace/transcripts \
  --output-folder video-name \
  --force
```

**What this creates:**
- `workspace/transcripts/video-name/transcript-{hash}.json` - Structured JSON with metadata, subtitles, extracted paragraphs
- `workspace/transcripts/video-name/transcript-{hash}.md` - Formatted Markdown with 5-minute timestamps
- `workspace/transcripts/video-name/original-{hash}.srt` - Raw subtitle file

#### 3. Download Subtitle File Only (SRT)

```bash
cd vendor/cprima/subxx-gist
uv run subxx subs "https://www.youtube.com/watch?v=VIDEO_ID" \
  --srt \
  --output-dir ../../workspace/transcripts/video-name
```

## Configuration

agents-pub includes a project-level configuration at `.subxx.toml`:

```toml
[project]
name = "agents-pub"
description = "Corporate publishing hub – subtitle extraction and editorial workflow"

[paths]
temp_dir = "workspace/temp"
draft_dir = "workspace/drafts"
transcript_dir = "workspace/transcripts"
published_dir = "editorial/published"

[fetch]
languages = ["en"]
format = "vtt"
sanitize_filenames = true
overwrite = false

[extract]
clean_text = true
timestamps = false
output_format = "markdown"
```

This configuration:
- Sets default output directory to `workspace/transcripts`
- Defaults to English subtitles
- Uses VTT format for downloads
- Enables filename sanitization
- Outputs Markdown by default

## Integration with agents-pub Workflow

### Step 1: Fetch Transcript

```bash
cd vendor/cprima/subxx-gist
uv run subxx subs "https://www.youtube.com/watch?v=9ryQ4Nb32zk" \
  --md \
  --timestamps 300 \
  --output-dir ../../workspace/transcripts \
  --output-folder aws-strands-agents-part-1 \
  --force
```

### Step 2: Generate Persona Summaries

```bash
uv run agents-pub summarize generate \
  workspace/transcripts/aws-strands-agents-part-1/transcript-{hash}.json
```

**Output:** `workspace/transcripts/aws-strands-agents-part-1/summaries.json`

### Step 3: Build HTML Pages

```bash
uv run agents-pub build pages \
  workspace/transcripts/aws-strands-agents-part-1/summaries.json
```

**Output:**
- `workspace/transcripts/aws-strands-agents-part-1/index.html` - with external CSS/JS
- `workspace/transcripts/aws-strands-agents-part-1/standalone.html` - fully self-contained
- `workspace/transcripts/aws-strands-agents-part-1/assets/` - CSS and JavaScript files

## Output Structure

When using `--output-folder`, subxx creates:

```
workspace/transcripts/{folder-name}/
├── original-{hash}.srt          # Raw subtitle file
├── transcript-{hash}.md         # Markdown with timestamps
└── transcript-{hash}.json       # Structured JSON:
                                #   - metadata (title, uploader, etc.)
                                #   - citations (APA, MLA, etc.)
                                #   - subtitles (parsed with timings)
                                #   - extracted_paragraphs
                                #   - extraction_info
```

The JSON structure is compatible with agents-pub's persona summarization:
- `metadata` → Video information for HTML templates
- `extracted_paragraphs` → Source text for LLM summaries
- `subtitles` → Original timing-preserved data

## File Naming

Files use an 8-character hash for uniqueness:
- Format: `{filename}-{hash}.{ext}`
- Hash: First 8 characters of SHA256(video_id)
- Example: `transcript-2c47fe2b.json` for video ID `9ryQ4Nb32zk`

## Common Options

| Option | Short | Description | Example |
|--------|-------|-------------|---------|
| `--md` | | Extract to Markdown | `--md` |
| `--txt` | | Extract to plain text | `--txt` |
| `--pdf` | | Extract to PDF | `--pdf` |
| `--timestamps` | `-t` | Add time markers (seconds) | `-t 300` (5 min) |
| `--output-dir` | `-o` | Output directory | `-o ../../workspace/transcripts` |
| `--output-folder` | | Organized folder structure | `--output-folder video-name` |
| `--langs` | `-l` | Language codes | `-l en` or `-l "en,de,fr"` |
| `--force` | | Overwrite existing files | `--force` |
| `--dry-run` | | Preview without downloading | `--dry-run` |

## Troubleshooting

### Module Not Found Error

```
ModuleNotFoundError: No module named 'yt_dlp'
```

**Solution:** Always run from within the subxx directory to use its virtual environment:

```bash
cd vendor/cprima/subxx-gist
uv run subxx subs ...
```

### Files Created in Wrong Location

If files appear in the repo root instead of `workspace/transcripts`:

**Problem:** Running from wrong directory or wrong `--output-dir` path

**Solution:** Use relative paths from the subxx directory:

```bash
cd vendor/cprima/subxx-gist
uv run subxx subs URL --output-dir ../../workspace/transcripts
```

### Missing Metadata in JSON

If `transcript.json` has `"metadata": null`:

**Problem:** subxx doesn't automatically fetch full video metadata

**Solution:** Use `tools/research/fetch_transcript.py` which:
1. Fetches metadata with `yt-dlp --dump-json`
2. Downloads thumbnail
3. Calls subxx for subtitles
4. Organizes everything into proper structure

```bash
python tools/research/fetch_transcript.py "https://www.youtube.com/watch?v=VIDEO_ID"
```

## For Full subxx Documentation

See: `vendor/cprima/subxx-gist/!README.md`

Complete reference includes:
- All commands (list, subs, batch, extract, serve)
- HTTP API usage
- Configuration file examples
- Testing and development
- Makefile shortcuts
