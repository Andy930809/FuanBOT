"""Skills loader and registry."""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml


class SkillsLoader:
    def __init__(self, workspace: Path, builtin_path: Path) -> None:
        self.workspace = workspace
        self.builtin_path = builtin_path

    def list_skills(self) -> List[Dict[str, Any]]:
        skills: List[Dict[str, Any]] = []

        user_skills_dir = self.workspace / "skills"
        if user_skills_dir.exists():
            skills.extend(self._scan_dir(user_skills_dir))

        if self.builtin_path.exists():
            skills.extend(self._scan_dir(self.builtin_path))

        return skills

    def get_always_skills(self) -> List[str]:
        return [
            skill["name"]
            for skill in self.list_skills()
            if skill.get("always") is True
        ]

    def load_skill(self, name: str) -> Optional[str]:
        for skill in self.list_skills():
            if skill["name"] == name:
                return Path(skill["location"]).read_text(encoding="utf-8")
        return None

    def load_skills_for_context(self, names: List[str]) -> str:
        contents: List[str] = []
        for name in names:
            content = self.load_skill(name)
            if content:
                contents.append(content)
        return "\n\n".join(contents)

    def build_skills_summary(self) -> str:
        skills = self.list_skills()
        if not skills:
            return ""

        lines = ["<skills>"]
        for skill in skills:
            available = str(skill["available"]).lower()
            lines.append(f"  <skill available=\"{available}\">")
            lines.append(f"    <name>{skill['name']}</name>")
            lines.append(f"    <description>{skill['description']}</description>")
            lines.append(f"    <location>{skill['location']}</location>")
            lines.append("  </skill>")
        lines.append("</skills>")
        return "\n".join(lines)

    def _scan_dir(self, dir_path: Path) -> List[Dict[str, Any]]:
        skills: List[Dict[str, Any]] = []
        for skill_dir in dir_path.iterdir():
            if not skill_dir.is_dir():
                continue

            skill_file = skill_dir / "SKILL.md"
            if not skill_file.exists():
                continue

            meta = self._parse_frontmatter(skill_file)
            if not meta:
                continue

            available = self._check_requirements(meta.get("requires", {}))
            skills.append(
                {
                    "name": meta.get("name"),
                    "description": meta.get("description"),
                    "location": str(skill_file),
                    "available": available,
                    "always": meta.get("always", False),
                }
            )

        return skills

    def _parse_frontmatter(self, file_path: Path) -> Dict[str, Any]:
        content = file_path.read_text(encoding="utf-8")
        if not content.startswith("---"):
            return {}

        try:
            _, meta_block, _ = content.split("---", 2)
        except ValueError:
            return {}

        data = yaml.safe_load(meta_block) or {}
        if not isinstance(data, dict):
            return {}
        return data

    def _check_requirements(self, requires: Dict[str, Any]) -> bool:
        for binary in requires.get("bins", []):
            if not shutil.which(binary):
                return False

        for env_var in requires.get("env", []):
            if not os.environ.get(env_var):
                return False

        return True
