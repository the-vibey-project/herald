"""Generate AGENTS.md, CLAUDE.md and GEMINI.md from docs/agents/instructions.toml.

``python scripts/agent_instructions.py`` writes them; ``... check`` fails when they differ.
"""

import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "docs" / "agents" / "instructions.toml"
TARGETS = ("AGENTS.md", "CLAUDE.md", "GEMINI.md")
BANNER = (
    "<!-- Generated from docs/agents/instructions.toml by scripts/agent_instructions.py -- "
    "edit that file, not this one. `python scripts/agent_instructions.py check` fails when "
    "they differ. -->"
)


class AgentInstructions:
    """Renders the agent rule files from one TOML source."""

    def render(self) -> str:
        """Return the markdown every target file contains."""
        data = tomllib.loads(SOURCE.read_text(encoding="utf-8"))
        lines = [f"# {data['title']}", "", BANNER, "", data["summary"].strip(), "", "## Rules", ""]
        lines += [f"- **{r['name']}.** {r['text']}" for r in data["rule"]]
        return "\n".join(lines) + "\n"

    def write(self) -> None:
        """Write every target file."""
        text = self.render()
        for name in TARGETS:
            (ROOT / name).write_text(text, encoding="utf-8")

    def check(self) -> bool:
        """Return whether every target file matches the source."""
        text = self.render()
        return all(
            (ROOT / n).exists() and (ROOT / n).read_text(encoding="utf-8") == text for n in TARGETS
        )


def main(argv: list[str]) -> int:
    """Entry point; module-level because it is the script's command-line contract."""
    tool = AgentInstructions()
    if argv == ["check"]:
        ok = tool.check()
        print("agent files up to date" if ok else "agent files differ: rerun without 'check'")
        return 0 if ok else 1
    tool.write()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
