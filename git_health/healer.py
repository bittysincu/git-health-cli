import os
import subprocess
from pathlib import Path


class Healer:
    def __init__(self, config):
        self.config = config
        # Heal only against a real local path the user pointed at. Never heal a
        # remote clone or the CWD fallback (F-1: self-modifying healer footgun).
        self.local_path = config.local_path if config.heal_safe else None

    def heal(self, analysis_report: dict) -> list:
        """Applies healing actions based on analysis. Returns list of actions taken."""
        actions = []
        if not self.local_path:
            print(
                "\n[WARNING] Self-healing skipped: target is not a local repository "
                "path. Healing a remote clone or the current working directory is "
                "disabled to avoid mutating unintended files."
            )
            return actions

        root: str = self.local_path  # guarded: non-None here
        # Heal README
        if not analysis_report["readme"].get("exists"):
            self._create_stub_readme(root)
            actions.append("Created basic README.md template")

        # Heal missing linter configs (Python example)
        if not analysis_report["lint"].get("configs_found"):
            self._create_default_linter_config(root)
            actions.append("Created default linter configuration (pyproject.toml)")

        # Apply automatic code fixes if possible
        fixed_files = self._apply_auto_fixers(root)
        if fixed_files:
            actions.append(f"Automatically fixed code style in: {', '.join(fixed_files)}")

        return actions

    def _create_stub_readme(self, root: str):
        template = """# Project Title

Brief description of what this project does.

## Installation

Install dependencies:
```
pip install -r requirements.txt
```

## Usage

Basic usage example.

## Contributing

Contributions are welcome! Please open an issue or PR.

## License

This project is licensed under the MIT License.
"""
        path = Path(root) / "README.md"
        path.write_text(template)

    def _create_default_linter_config(self, root: str):
        config = """
[tool.ruff]
line-length = 88
target-version = "py38"
[tool.ruff.lint]
select = ["E", "W", "F"]

[tool.black]
line-length = 88
"""
        path = Path(root) / "pyproject.toml"
        if not path.exists():
            path.write_text(config)

    def _apply_auto_fixers(self, root: str) -> list:
        """Attempts to run automatic code formatters. Non-destructive if they fail."""
        fixed = []
        # Abort on large repositories to prevent long-blocking operations.
        file_count = sum(1 for _, _, files in os.walk(root) for _ in files)
        if file_count > 1000:
            print(f"\n[WARNING] Repository is large ({file_count} files). Skipping auto-fixers.")
            return fixed

        for fixer in ["ruff", "black"]:
            try:
                # Pass command as a list to subprocess (no shell) for security.
                if fixer == "black":
                    cmd = [fixer, "."]  # black formats in place; no --fix flag exists
                else:
                    cmd = [fixer, "--fix", "."]
                proc = subprocess.run(cmd, capture_output=True, text=True, cwd=root, timeout=30)
                if proc.returncode != 0:
                    continue
                out = (proc.stdout + proc.stderr).lower()
                # Per-fixer success detection (Bumble QA-2 fold-in):
                # - black prints "reformatted" on real changes
                # - ruff prints "fixed" but also "0 errors" when clean -> exclude
                if fixer == "black":
                    changed = "reformatted" in out
                else:
                    changed = "fixed" in out and "0 errors" not in out
                if changed:
                    fixed.append(fixer)
            except Exception:
                # Fixers not installed or failed; continue silently.
                pass
        return fixed
