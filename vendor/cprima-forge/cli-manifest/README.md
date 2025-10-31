# cli-manifest

Generate a reusable manifest from a Typer or Click application. The manifest can be serialized to JSON for automation or rendered to Markdown for documentation.

## Quick start

Install in your project:

```bash
pip install cli-manifest
```

Generate a manifest for your CLI:

```python
from cli_manifest import write_manifest
from myapp import app  # Typer/Click app

write_manifest(app, "docs/cli.json", root_command_name="myapp")
```
