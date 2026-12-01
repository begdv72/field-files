#!/usr/bin/env python3
"""Раскладка копий полевых материалов «Тихие протоки».

Запуск из корня проекта:

    python organize.py

Скрипт берёт обычные файлы верхнего уровня input/, создаёт их копии
в output/ по правилам README.md и обновляет report.md.
Оригиналы в input/ не изменяются и не удаляются.
"""

from __future__ import annotations

import shutil
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INPUT_DIR = ROOT / "input"
OUTPUT_DIR = ROOT / "output"
REPORT_PATH = ROOT / "report.md"

COPIED = "скопирован"
SKIPPED = "пропущен"
CONFLICT = "конфликт"

CHUNK_SIZE = 1024 * 1024


def destination_for(source: Path) -> tuple[Path, str]:
    """Вернуть путь копии и описание правила, по которому он выбран."""
    suffix = source.suffix.lower()

    if suffix == ".txt":
        return OUTPUT_DIR / "notes" / source.name, "правило .txt → output/notes/"
    if suffix == ".jpg":
        return OUTPUT_DIR / "photos" / source.name, "правило .jpg → output/photos/"
    if source.name == "field-guide.md":
        return OUTPUT_DIR / "guides" / source.name, "правило field-guide.md → output/guides/"

    return OUTPUT_DIR / "review" / source.name, "правило «остальные файлы» → output/review/"


def same_content(left: Path, right: Path) -> bool:
    """Сравнить содержимое двух файлов побайтово."""
    if left.stat().st_size != right.stat().st_size:
        return False

    with left.open("rb") as first, right.open("rb") as second:
        while True:
            chunk = first.read(CHUNK_SIZE)
            if chunk != second.read(CHUNK_SIZE):
                return False
            if not chunk:
                return True


def relative(path: Path) -> str:
    """Путь относительно корня проекта в виде, удобном для отчёта."""
    return path.relative_to(ROOT).as_posix()


def process(source: Path) -> tuple[str, str, str, str]:
    """Разложить один файл и вернуть строку отчёта."""
    destination, rule = destination_for(source)
    destination.parent.mkdir(parents=True, exist_ok=True)

    if destination.exists():
        if destination.is_file() and same_content(source, destination):
            return (
                relative(source),
                relative(destination),
                SKIPPED,
                f"{rule}; копия уже существует, содержимое совпадает",
            )

        return (
            relative(source),
            relative(destination),
            CONFLICT,
            f"{rule}; по этому пути уже есть файл с другим содержимым — "
            "копия не создана, оба файла сохранены",
        )

    shutil.copy2(source, destination)
    return (
        relative(source),
        relative(destination),
        COPIED,
        f"{rule}; создана новая копия",
    )


def write_report(rows: list[tuple[str, str, str, str]]) -> None:
    """Записать report.md: по одной строке на каждый входной файл."""
    lines = [
        "# Отчёт о раскладке материалов",
        "",
        "| Исходный файл | Копия | Статус | Причина |",
        "|---|---|---|---|",
    ]
    lines.extend(
        f"| `{source}` | `{destination}` | {status} | {reason} |"
        for source, destination, status, reason in rows
    )

    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    if not INPUT_DIR.is_dir():
        print(f"Не найдена папка входных материалов: {relative(INPUT_DIR)}", file=sys.stderr)
        return 1

    sources = sorted(
        (path for path in INPUT_DIR.iterdir() if path.is_file()),
        key=lambda path: (path.name.casefold(), path.name),
    )

    rows = [process(source) for source in sources]
    write_report(rows)

    counts = Counter(row[2] for row in rows)
    for source, destination, status, _reason in rows:
        print(f"[{status}] {source} -> {destination}")

    print()
    print(f"Всего файлов: {len(rows)}")
    for status in (COPIED, SKIPPED, CONFLICT):
        print(f"  {status}: {counts.get(status, 0)}")
    print(f"Отчёт: {relative(REPORT_PATH)}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
