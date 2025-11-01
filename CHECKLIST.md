# Publishing Checklist

Quick reference for publishing video summaries to GitHub Pages.

## Prerequisites

- [ ] Video URL ready
- [ ] `OPENROUTER_API_KEY` set in `.env`
- [ ] GitHub CLI authenticated (`gh auth status`)

## Step 1: Fetch Transcript

```bash
uv run --directory vendor/cprima/subxx-gist subxx subs \
  "https://www.youtube.com/watch?v=VIDEO_ID" \
  --md --timestamps 300 \
  --output-dir "workspace/transcripts/video-slug" \
  --force
```

**Output**: `workspace/transcripts/video-slug/transcript-*.json`

## Step 2: Generate Summaries

```bash
uv run agents-pub summarize generate \
  "workspace/transcripts/video-slug/transcript-*.json" \
  --no-validate
```

**Output**: `workspace/transcripts/video-slug/summaries.json`

## Step 3: Build HTML

```bash
uv run agents-pub build pages \
  "workspace/transcripts/video-slug/summaries.json"
```

**Output**:
- `workspace/transcripts/video-slug/index.html`
- `workspace/transcripts/video-slug/standalone.html`
- `workspace/transcripts/video-slug/assets/`

## Step 4: Add to Schedule

Edit `data/channels/schedule.yaml`:

```yaml
entries:
  - channel: agents-app-gh-pages
    status: in-progress
    publication_id: video-slug
    summary_path: workspace/transcripts/video-slug/summaries.json
    transcript_source: workspace/transcripts/video-slug
    persona_ids: ["developer", "architect", "manager"]
    notes: "Video title and description"
```

## Step 5: Preview Publication

```bash
# Check what will be published
uv run agents-pub publish status

# Dry run
uv run python tools/publish/github_pages.py \
  --channel agents-app-gh-pages \
  --dry-run
```

## Step 6: Publish

```bash
uv run python tools/publish/github_pages.py \
  --channel agents-app-gh-pages
```

**Result**:
- ✓ Content pushed to gh-pages branch
- ✓ Schedule updated to "shipped"
- ✓ Available at: `https://cprima-playground.github.io/agents-app/docs/video-slug/`

## Step 7: Commit & Push

```bash
git add data/channels/schedule.yaml
git commit -m "docs: publish video-slug"
git push
```

---

## Quick Commands

| Task | Command |
|------|---------|
| Check schedule | `uv run agents-pub publish status` |
| List channels | `uv run agents-pub config channels` |
| Help | `uv run agents-pub --help` |

## Troubleshooting

**Transcript fetch fails?**
- Check video is publicly accessible
- Verify video has captions

**Summarize fails?**
- Check `OPENROUTER_API_KEY` in `.env`
- Try with `--validate` flag removed

**Publish fails?**
- Check `gh auth status`
- Verify channel exists in `data/channels/catalog.yaml`
- Ensure `transcript_source` path is correct in schedule
