import logging
import os
from pathlib import Path

try:
    import pdfplumber
except ImportError:
    pdfplumber = None

try:
    import fitz
except ImportError:
    fitz = None

try:
    from pdf2image import convert_from_path
    from pytesseract import image_to_string
except ImportError:
    convert_from_path = None
    image_to_string = None

try:
    import docx
except ImportError:
    docx = None


def extract_text_from_pdf(path, ocr_config=None):
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"PDF файл не найден: {path}")

    if pdfplumber:
        try:
            with pdfplumber.open(path) as pdf:
                texts = [page.extract_text() or "" for page in pdf.pages]
            text = "\n\n".join(texts).strip()
            if text:
                return text
        except Exception:
            logging.exception("Ошибка извлечения текста из PDF с помощью pdfplumber")

    if fitz:
        try:
            doc = fitz.open(path)
            texts = [page.get_text() for page in doc]
            text = "\n\n".join(texts).strip()
            if text:
                return text
        except Exception:
            logging.exception("Ошибка извлечения текста из PDF с помощью PyMuPDF")

    if convert_from_path and image_to_string:
        try:
            pages = convert_from_path(str(path), dpi=ocr_config.get("dpi", 300))
            text = "\n\n".join(image_to_string(page, lang=ocr_config.get("language", "rus")) for page in pages)
            return text.strip()
        except Exception:
            logging.exception("Ошибка OCR для PDF")

    raise RuntimeError(f"Не удалось извлечь текст из PDF: {path}")


def extract_text_from_docx(path):
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"DOCX файл не найден: {path}")

    if docx is None:
        raise RuntimeError("python-docx не установлен")

    document = docx.Document(str(path))
    paragraphs = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
    return "\n\n".join(paragraphs).strip()


def extract_text_from_html(path):
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"HTML файл не найден: {path}")

    return path.read_text(encoding="utf-8", errors="ignore")


def extract_text(path, ocr_config=None):
    if isinstance(path, Path):
        path = str(path)

    extension = os.path.splitext(path)[1].lower()
    if extension == ".pdf":
        return extract_text_from_pdf(path, ocr_config or {})
    if extension in {".docx", ".doc"}:
        return extract_text_from_docx(path)
    if extension in {".html", ".htm"}:
        return extract_text_from_html(path)

    raise RuntimeError(f"Неподдерживаемый тип файла для извлечения текста: {extension}")


def extract_text_for_document(document, ocr_config=None):
    if document.get("text"):
        return document["text"]

    path = document.get("path")
    if path:
        return extract_text(path, ocr_config or {})

    raise RuntimeError("Документ не содержит текста и не имеет пути к файлу для извлечения")
