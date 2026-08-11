import os
import subprocess
from pathlib import Path

class Healer:
    def __init__(self, config):
        self.config = config
        self.local_path = config.local_path or "."

    def heal(self, analysis_report: dict) -> list:
        """Applies healing actions based on analysis. Returns list of actions taken."""
        actions = []

        # Heal README
        if not analysis_report["readme"]["exists"]:
            self._create_stub_readme()
            actions.append("Created basic README.md template")

        # Heal missing linter configs (Python example)
        if not analysis_report["lint"]["configs_found"]:
            self._create_default_linter_config()
            actions.append("Created default linter configuration (pyproject.toml)")
        
        # Apply automatic code fixes if possible
        fixed_files = self._apply_auto_fixers()
        if fixed_files:
            actions.append(f"Automatically fixed code style in: {', '.join(fixed_files)}")

        return actions

    def _create_stub_readme(self):
        template = """# Project Title

Brief description of what this project does.

## Installation

Install dependencies:
\`\`\`
pip install -r requirements.txt
\`\`\`

## Usage

Basic usage example.

## Contributing

Contributions are welcome! Please open an issue or PR.

## License

This project is licensed under the MIT License.
"""
        path = Path(self.local_path) / "README.md"
        path.write_text(template)

    def _create_default_linter_config(self):
        config = """
[tool.ruff]
line-length = 88
target-version = "py38"
[tool.ruff.lint]
select = ["E", "W", "F"]

[tool.black]
line-length = 88
"""
        path = Path(self.local_path) / "pyproject.toml"
        if not path.exists():
            path.write_text(config)

    def _apply_auto_fixers(self) -> list:
        """Attempts to run automatic code formatters. Non-destructive if they fail."""
        fixed = []
        # FIX QA-3: Abort on large repositories to prevent long-blocking operations.
        file_count = sum(1 for _, _, files in os.walk(self.local_path) for _ in files)
        if file_count > 1000:
            print(f"\n[WARNING] Repository is large ({file_count} files). Skipping auto-fixers.")
            return fixed

        for fixer in ["ruff", "black"]:
            try:
                # FIX QA-1: Pass command as a list to subprocess (no shell) for security.
                proc = subprocess.run([fixer, "--fix", "."], capture_output=True, text=True, cwd=self.local_path, timeout=30)
                if proc.returncode == 0 and "reformatted" in proc.stdout.lower():
                    fixed.append(fixer)
            except Exception:
                # Fixers not installed or failed; continue silently.
                pass
        return fixed
