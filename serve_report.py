"""serve_report.py — страница отчёта organize.py для Docker-режима.

Читает report.md и output/ при каждом запросе, поэтому после повторного
прогона достаточно обновить страницу. Только стандартная библиотека.

Запуск: python serve_report.py  (HOST/PORT — из переменных окружения)
"""

import html
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPORT_PATH = ROOT / "report.md"
OUTPUT_DIR = ROOT / "output"

PAGE = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>organize.py — отчёт последнего прогона</title>
<style>
  body {{ margin: 0; background: #f8fafc; color: #0f172a;
         font: 16px/1.55 system-ui, "Segoe UI", sans-serif; }}
  main {{ max-width: 1060px; margin: 0 auto; padding: 32px 24px 48px; }}
  h1 {{ font-size: 26px; margin: 0 0 6px; }}
  .sub {{ color: #475569; margin: 0 0 20px; }}
  .chips {{ margin: 0 0 24px; }}
  .chip {{ display: inline-block; padding: 3px 12px; border-radius: 999px;
          margin-right: 8px; font-size: 14px; font-weight: 600; }}
  .copied  {{ background: #dcfce7; color: #166534; }}
  .skipped {{ background: #e2e8f0; color: #334155; }}
  .conflict{{ background: #ffedd5; color: #9a3412; }}
  h2 {{ font-size: 20px; margin: 28px 0 10px; }}
  table {{ border-collapse: collapse; width: 100%; background: #fff;
          border: 1px solid #cbd5e1; }}
  th, td {{ border: 1px solid #e2e8f0; padding: 8px 12px; text-align: left;
           vertical-align: top; }}
  th {{ background: #f1f5f9; }}
  td.status {{ white-space: nowrap; font-weight: 600; }}
  .st-copied  {{ color: #166534; }}
  .st-skipped {{ color: #334155; }}
  .st-conflict{{ color: #9a3412; }}
  code {{ background: #f1f5f9; padding: 1px 5px; border-radius: 4px; }}
  .tree {{ background: #fff; border: 1px solid #cbd5e1; padding: 14px 18px;
          font-family: Consolas, monospace; font-size: 14px; }}
  .tree div {{ padding: 1px 0; }}
  .size {{ color: #475569; }}
  footer {{ margin-top: 32px; color: #475569; font-size: 14px; }}
</style>
</head>
<body>
<main>
<h1>organize.py — отчёт последнего прогона</h1>
<p class="sub">Экспедиция «Тихие протоки»: раскладка копий входящих материалов
по согласованным папкам. Страница перечитывает отчёт при каждом запросе —
после повторного прогона достаточно обновить её.</p>
<div class="chips">{chips}</div>
{report_html}
<h2>Содержимое output/</h2>
<div class="tree">{tree}</div>
<footer>Учебный проект: материалы экспедиции вымышлены. Отчёт в исходном
формате: <a href="/report.md">/report.md</a> · живость: <a href="/health">/health</a></footer>
</main>
</body>
</html>"""


def read_report():
    """Возвращает (таблица_html, строка_итогов) из report.md."""
    if not REPORT_PATH.is_file():
        return ("<p>Отчёта ещё нет — выполните прогон: "
                "<code>python organize.py</code></p>"), ""
    lines = REPORT_PATH.read_text(encoding="utf-8").splitlines()
    table, total = [], ""
    for line in lines:
        s = line.strip()
        if s.startswith("Итого:"):
            total = s
        elif s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if all(set(c) <= set("-: ") for c in cells):
                continue  # разделитель шапки
            tag = "th" if not table else "td"
            row = "".join(f"<{tag}>{html.escape(c)}</{tag}>" for c in cells)
            table.append(f"<tr>{row}</tr>")
    if table:
        table[0] = table[0].replace("<th>", '<th scope="col">')
        html_table = "<table>" + "".join(table) + "</table>"
        # статус в третьем столбце — цветом
        for st, cls in (("скопирован", "st-copied"),
                        ("пропущен", "st-skipped"),
                        ("конфликт", "st-conflict")):
            html_table = html_table.replace(f"<td>{st}", f'<td class="status {cls}">{st}')
    else:
        html_table = "<p>В отчёте нет таблицы.</p>"
    return html_table, total


def chips_from(total):
    """Цветные счётчики из строки «Итого: N скопирован, N пропущен, N конфликт.»"""
    chips = []
    for st, cls in (("скопирован", "copied"), ("пропущен", "skipped"),
                    ("конфликт", "conflict")):
        i = total.find(f" {st}")
        if i < 0:
            continue
        n = total[:i].rsplit(maxsplit=1)[-1].strip(" ,.")
        chips.append(f'<span class="chip {cls}">{html.escape(n)} {st}</span>')
    return "".join(chips)


def output_tree():
    """Дерево output/ с размерами файлов (КБ)."""
    if not OUTPUT_DIR.is_dir():
        return "<div>Папки output/ ещё нет — выполните прогон.</div>"
    rows = []
    for dirpath, dirnames, filenames in os.walk(OUTPUT_DIR):
        dirnames.sort()
        rel = Path(dirpath).relative_to(OUTPUT_DIR)
        indent = "&nbsp;&nbsp;" * (len(rel.parts))
        label = "output/" if not rel.parts else f"{rel.as_posix()}/"
        rows.append(f"<div>{indent}<strong>{html.escape(label)}</strong></div>")
        for name in sorted(filenames):
            size = (Path(dirpath) / name).stat().st_size
            rows.append(f'<div>{indent}&nbsp;&nbsp;{html.escape(name)} '
                        f'<span class="size">— {size / 1024:.1f} КБ</span></div>')
    return "".join(rows)


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/":
            table, total = read_report()
            page = PAGE.format(chips=chips_from(total),
                               report_html=table, tree=output_tree())
            self._send(200, page, "text/html; charset=utf-8")
        elif path == "/report.md":
            body = REPORT_PATH.read_text(encoding="utf-8") if REPORT_PATH.is_file() \
                else "Отчёта ещё нет."
            self._send(200, body, "text/plain; charset=utf-8")
        elif path == "/health":
            self._send(200, json.dumps({"ok": True}), "application/json; charset=utf-8")
        else:
            self._send(404, "Не найдено", "text/plain; charset=utf-8")

    def log_message(self, *args):
        pass  # тише в логах контейнера


def main():
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Страница отчёта: http://{host}:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    sys.exit(main())
