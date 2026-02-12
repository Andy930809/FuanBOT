from __future__ import annotations

from pathlib import Path

from fuanagent.agent.skills import SkillsLoader


def _write_skill(path: Path, name: str, description: str, always: bool = False) -> None:
    content = (
        "---\n"
        f"name: {name}\n"
        f"description: {description}\n"
        f"always: {str(always).lower()}\n"
        "---\n\n"
        f"# {name}\n"
        "Do something.\n"
    )
    path.write_text(content, encoding="utf-8")


def test_skills_loader_lists_and_loads(tmp_path: Path):
    workspace = tmp_path / "workspace"
    builtin = tmp_path / "builtin"
    user_skill_dir = workspace / "skills" / "user-skill"
    builtin_skill_dir = builtin / "builtin-skill"
    user_skill_dir.mkdir(parents=True)
    builtin_skill_dir.mkdir(parents=True)

    _write_skill(user_skill_dir / "SKILL.md", "user-skill", "User skill")
    _write_skill(builtin_skill_dir / "SKILL.md", "builtin-skill", "Builtin skill", always=True)

    loader = SkillsLoader(workspace, builtin)
    skills = loader.list_skills()

    names = {skill["name"] for skill in skills}
    assert names == {"user-skill", "builtin-skill"}

    always = loader.get_always_skills()
    assert always == ["builtin-skill"]

    content = loader.load_skill("user-skill")
    assert content is not None
    assert "User skill" in content

    summary = loader.build_skills_summary()
    assert "<skills>" in summary
    assert "builtin-skill" in summary
