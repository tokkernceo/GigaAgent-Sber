"""Модульные скиллы: наборы инструкций для модели, включаемые пользователем."""

from dataclasses import dataclass, field
from pathlib import Path
import json
from typing import List, Optional


SKILLS_DIR = Path.home() / ".gigachat" / "skills"


@dataclass
class Skill:
    """Один скилл: имя, описание и текст инструкции для модели."""

    name: str
    description: str
    instruction: str
    enabled: bool = False


class SkillStore:
    """Хранилище скиллов в JSON-файле."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or (SKILLS_DIR / "skills.json")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._skills: dict[str, Skill] = {}
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            self._skills = {
                "html-audit": Skill(
                    name="html-audit",
                    description="Глубокий аудит HTML: безопасность, доступность, устаревшие теги.",
                    instruction=(
                        "Ты — эксперт по HTML. Проверяй: безопасность форм (method, rel=\"noopener noreferrer\"), "
                        "дубликаты id, устаревшие теги (center, marquee, font, bgcolor), читаемость контраста, "
                        "валидность (закрывающие теги, </html>, lang, viewport, alt). "
                        "Перечисляй проблемы по важности и давай конкретные исправления."
                    ),
                ),
                "refactor": Skill(
                    name="refactor",
                    description="Рефакторинг кода: читаемость, производительность, best practices.",
                    instruction=(
                        "Ты — senior разработчик. Предлагай улучшения читаемости, производительности, "
                        "best practices и устранение code smells. Показывай примеры до/после."
                    ),
                ),
                "security": Skill(
                    name="security",
                    description="Проверка безопасности: инъекции, XSS, небезопасные формы.",
                    instruction=(
                        "Ты — специалист по безопасности. Ищи XSS, SQL-инъекции, небезопасные формы, "
                        "открытые редиректы, отсутствие валидации. Указывай пути и строки."
                    ),
                ),
            }
            self._save()
        else:
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                self._skills = {
                    item["name"]: Skill(**item) for item in data.get("skills", [])
                }
            except Exception:
                self._skills = {}

    def _save(self) -> None:
        payload = {"skills": [skill.__dict__ for skill in self._skills.values()]}
        self.path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def list(self) -> List[Skill]:
        return list(self._skills.values())

    def get(self, name: str) -> Optional[Skill]:
        return self._skills.get(name)

    def add(self, skill: Skill) -> None:
        self._skills[skill.name] = skill
        self._save()

    def remove(self, name: str) -> bool:
        if name in self._skills:
            del self._skills[name]
            self._save()
            return True
        return False

    def set_enabled(self, name: str, enabled: bool) -> bool:
        skill = self._skills.get(name)
        if not skill:
            return False
        skill.enabled = enabled
        self._save()
        return True

    def active_instruction(self) -> str:
        """Собрать текст инструкций всех включённых скиллов."""
        parts = [s.instruction for s in self._skills.values() if s.enabled]
        return "\n\n".join(parts)