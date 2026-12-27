"""organize.py — раскладка копий материалов полевого дня по правилам README.md.

Программа берёт обычные файлы верхнего уровня input/ и раскладывает их копии
по согласованным папкам output/, после чего перезаписывает report.md в корне
проекта. Оригиналы остаются в input/, имена файлов у копий сохраняются.

Запуск: python organize.py  (Python 3.14, только стандартная библиотека)
"""

import filecmp
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INPUT_DIR = ROOT / "input"
OUTPUT_DIR = ROOT / "output"
REPORT_PATH = ROOT / "report.md"


def classify(name: str) -> tuple[Path, str]:
    """Папка назначения и причина по правилам README («Правила раскладки копий»)."""
    if name == "field-guide.md":
        return OUTPUT_DIR / "guides", "имя field-guide.md — справочник направляется в guides/"
    suffix = Path(name).suffix.lower()
    if suffix == ".txt":
        return OUTPUT_DIR / "notes", "расширение .txt — заметки направляются в notes/"
    if suffix in (".jpg", ".jpeg"):
        return OUTPUT_DIR / "photos", "расширение .jpg/.jpeg — снимки направляются в photos/"
    return OUTPUT_DIR / "review", "формат не распознан — на ручную проверку в review/"


def same_content(src: Path, dst: Path) -> bool:
    """Побайтовое сравнение оригинала и существующей копии."""
    if not dst.is_file():
        return False
    if src.stat().st_size != dst.stat().st_size:
        return False
    return filecmp.cmp(src, dst, shallow=False)


def escape_cell(text: str) -> str:
    """Готовит текст для ячейки Markdown-таблицы."""
    return text.replace("|", "\\|").replace("\n", " ")


def main() -> int:
    if not INPUT_DIR.is_dir():
        print(f"Не найдена папка входящих материалов: {INPUT_DIR}", file=sys.stderr)
        return 1

    # Только обычные файлы верхнего уровня input/; порядок строк отчёта
    # устойчивый — сортировка по имени файла.
    sources = sorted(
        (p for p in INPUT_DIR.iterdir() if p.is_file()),
        key=lambda p: p.name,
    )

    rows: list[tuple[str, str, str, str]] = []
    counts = {"скопирован": 0, "пропущен": 0, "конфликт": 0}

    for src in sources:
        dest_dir, rule = classify(src.name)
        dest = dest_dir / src.name

        if dest.exists() and same_content(src, dest):
            status = "пропущен"
            reason = (
                f"{rule}; копия уже существует и совпадает по содержимому — "
                "оставлена без изменений"
            )
        elif dest.exists():
            # Конфликт: исходник остаётся в input/, прежняя копия — в output/,
            # дополнительная копия не создаётся (по README).
            status = "конфликт"
            reason = (
                f"{rule}; на месте копии уже есть файл с тем же именем, но "
                "содержимое отличается — оба файла сохранены на своих местах, "
                "решение за координатором"
            )
        else:
            dest_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
            status = "скопирован"
            reason = f"{rule}; копии ранее не было — создана"

        counts[status] += 1
        rows.append(
            (
                src.relative_to(ROOT).as_posix(),
                dest.relative_to(ROOT).as_posix(),
                status,
                reason,
            )
        )

    # Отчёт перезаписывается при каждом прогоне: одна строка на входной файл,
    # четыре столбца, порядок строк совпадает с sources.
    lines = [
        "# Отчёт organize.py",
        "",
        "| Исходный путь | Путь назначения | Статус | Причина |",
        "|---|---|---|---|",
    ]
    lines.extend(
        f"| {escape_cell(s)} | {escape_cell(d)} | {escape_cell(st)} | {escape_cell(r)} |"
        for s, d, st, r in rows
    )
    lines += [
        "",
        f"Итого: {counts['скопирован']} скопирован, "
        f"{counts['пропущен']} пропущен, {counts['конфликт']} конфликт.",
        "",
    ]
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")

    print(
        f"Готово: {counts['скопирован']} скопирован, "
        f"{counts['пропущен']} пропущен, {counts['конфликт']} конфликт. "
        "Отчёт: report.md"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
