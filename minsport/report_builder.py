import logging
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def build_pdf_report(output_path, report_date, sections):
    logging.info("Генерация PDF-отчёта: %s", output_path)
    doc = SimpleDocTemplate(output_path, pagesize=A4, rightMargin=2*cm, leftMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm)
    styles = getSampleStyleSheet()
    story = []

    title_style = ParagraphStyle(
        "Title",
        parent=styles["Heading1"],
        alignment=1,
        spaceAfter=12,
    )
    story.append(Paragraph(f"Ежедневный дайджест Минспорт — {report_date}", title_style))
    story.append(Spacer(1, 12))

    normal_style = styles["BodyText"]
    heading_style = styles["Heading2"]
    small_style = ParagraphStyle("Small", parent=styles["BodyText"], fontSize=10, textColor=colors.gray)

    for source, items in sections.items():
        story.append(Paragraph(f"Источник: {source}", heading_style))
        story.append(Spacer(1, 8))
        for item in items:
            metadata = item.get("metadata", {})
            row = [
                Paragraph(f"<b>{item.get('title', 'Документ')}</b>", normal_style),
                Paragraph(f"Отправитель: {item.get('sender', '-')}", small_style),
            ]
            story.append(Paragraph(f"<b>Документ:</b> {item.get('title', 'Документ')}", normal_style))
            story.append(Paragraph(f"<b>Отправитель:</b> {item.get('sender', '-')}", normal_style))
            story.append(Paragraph(f"<b>Резюме:</b> {item.get('summary', '')}", normal_style))
            story.append(Spacer(1, 10))

    doc.build(story)
    logging.info("PDF-отчёт создан")
