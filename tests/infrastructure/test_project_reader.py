from pathlib import Path

import pytest

from herald.domain.catalog import OssProject
from herald.infrastructure.project_reader import ProjectReader

PROJECT = OssProject("p", "P", "https://r", "https://discord.gg/x", "https://d", "pitch")


def test_project_reader_keeps_prose_and_drops_markup(tmp_path: Path) -> None:
    (tmp_path / "README.md").write_text(
        "# Title\n\n![badge](https://b.svg)\n\n<p align=center><img src=x.png></p>\n\n"
        "Vibey is a **free** orchestrator, see [the docs](https://d) for `more`.\n"
        "It runs locally.\n\n```bash\nrm -rf /\n```\n\n| a | b |\n|---|---|\n\n- a list item\n\n> a quote\n"
    )
    (tmp_path / "CONTRIBUTING.md").write_text("Contributions are welcome from everyone.\n")
    text = ProjectReader(tmp_path).read(PROJECT)
    assert [c.title for c in text.chapters] == ["README.md", "CONTRIBUTING.md"]
    assert (
        text.chapters[0].text
        == "Vibey is a free orchestrator, see the docs for more. It runs locally."
    )
    assert "rm -rf" not in text.full_text()


def test_project_reader_skips_empty_documents_and_needs_at_least_one(tmp_path: Path) -> None:
    (tmp_path / "README.md").write_text("# Only a heading\n")
    with pytest.raises(FileNotFoundError, match="no README"):
        ProjectReader(tmp_path).read(PROJECT)


def test_project_reader_refuses_private_roots(tmp_path: Path) -> None:
    private = tmp_path / "Personal"
    private.mkdir()
    with pytest.raises(ValueError, match="private folder"):
        ProjectReader(private)
