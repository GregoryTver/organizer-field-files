FROM python:3.12-slim

WORKDIR /app

COPY organize.py serve_report.py ./
COPY input ./input
COPY demo ./demo

ENV HOST=0.0.0.0 \
    PORT=8000

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --retries=3 --start-period=5s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"

# При старте выполняется прогон раскладки, затем поднимается страница отчёта.
CMD ["sh", "-c", "python organize.py && exec python serve_report.py"]
