import argparse
import logging
import sys
from datetime import date
from pathlib import Path

from config import load_config
from esed import EsedCrawler
from extractor import extract_text_for_document
from gospochta import GospochtaCrawler
from report_builder import build_pdf_report
from summarizer import OllamaSummarizer


def setup_logging(config):
    level = getattr(logging, config["logging"].get("level", "INFO").upper(), logging.INFO)
    log_file = Path(config["logging"]["file"])
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(log_file, encoding="utf-8"),
        ],
    )


def gather_documents(config):
    esed = EsedCrawler(config.get("esed", {}))
    gospochta = GospochtaCrawler(config.get("gospochta", {}))

    documents = []
    try:
        documents.extend(esed.fetch_documents())
    except Exception as exc:
        logging.exception("Ошибка сбора документов из ЕСЭД Дело")

    try:
        documents.extend(gospochta.fetch_documents())
    except Exception as exc:
        logging.exception("Ошибка сбора писем из Госпочты")

    return documents


def summarize_documents(documents, config):
    test_mode = config.get("test_mode", False)
    summarizer = OllamaSummarizer(config.get("ollama", {}), test_mode=test_mode)
    summarized = []

    for document in documents:
        source = document.get("source", "unknown")
        title = document.get("title") or document.get("id") or "Документ"
        logging.info("Обрабатываю документ: %s (%s)", title, source)

        try:
            text = extract_text_for_document(document, config.get("ocr", {}))
            summary = summarizer.summarize(text, title=title, source=source)
        except Exception:
            logging.exception("Ошибка суммаризации документа %s", title)
            summary = "Не удалось получить резюме."

        summarized.append({
            "source": source,
            "id": document.get("id"),
            "title": title,
            "sender": document.get("sender", "-"),
            "summary": summary,
            "metadata": document.get("metadata", {}),
        })

    return summarized


def build_report(summaries, config):
    output_dir = Path(config["output_dir"])
    today = date.today().strftime("%Y-%m-%d")
    output_file = output_dir / f"{today}_daily_summary.pdf"

    sections = {}
    for item in summaries:
        sections.setdefault(item["source"], []).append(item)

    build_pdf_report(str(output_file), today, sections)
    logging.info("Отчёт сохранён: %s", output_file)


def parse_args():
    parser = argparse.ArgumentParser(description="Минспорт Daily Summary Agent")
    parser.add_argument(
        "--test-mode",
        action="store_true",
        help="Запустить агент в тестовом режиме с поддельными документами",
    )
    return parser.parse_args()


def main():
    try:
        script_dir = Path(__file__).resolve().parent
        config = load_config(str(script_dir / "config.yaml"))
        args = parse_args()
        if args.test_mode:
            config["test_mode"] = True
            config.setdefault("esed", {})["test_mode"] = True
            config.setdefault("gospochta", {})["test_mode"] = True

        setup_logging(config)
        logging.info("Запуск агента Минспорт")
        if config.get("test_mode"):
            logging.info("Режим: тестовый режим (Fake documents)")

        documents = gather_documents(config)
        summaries = summarize_documents(documents, config)
        build_report(summaries, config)

        logging.info("Завершено успешно")
    except Exception:
        logging.exception("Не удалось выполнить основной цикл агента")
        sys.exit(1)


if __name__ == "__main__":
    main()
