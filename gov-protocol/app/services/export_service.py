import io
from datetime import datetime
from docx import Document
from sqlalchemy.orm import Session
from app.models.meeting import Meeting
from app.models.protocol import Protocol, Assignment


def _get_data(meeting_id: int, db: Session):
    meeting = db.get(Meeting, meeting_id)
    protocol = db.query(Protocol).filter_by(meeting_id=meeting_id).first()
    assignments = db.query(Assignment).filter_by(protocol_id=protocol.id).all() if protocol else []
    return meeting, protocol, assignments


def generate_docx(meeting_id: int, db: Session) -> bytes:
    meeting, protocol, assignments = _get_data(meeting_id, db)
    doc = Document()

    heading = doc.add_heading("ПРОТОКОЛ СОВЕЩАНИЯ", 0)
    heading.alignment = 1
    doc.add_paragraph(f"Наименование: {meeting.title}")
    doc.add_paragraph(f"Дата: {meeting.date.strftime('%d.%m.%Y')}")
    doc.add_paragraph("Администрация Камчатского края")
    doc.add_paragraph("")

    if protocol and protocol.summary:
        doc.add_heading("I. КРАТКАЯ СВОДКА", 1)
        doc.add_paragraph(protocol.summary)
        doc.add_paragraph("")

    if assignments:
        doc.add_heading("II. ПОРУЧЕНИЯ", 1)
        table = doc.add_table(rows=1, cols=4)
        table.style = "Table Grid"
        hdr = table.rows[0].cells
        for i, txt in enumerate(["№", "Ответственный", "Поручение", "Срок"]):
            hdr[i].text = txt
        for i, a in enumerate(assignments, 1):
            row = table.add_row().cells
            row[0].text = str(i)
            row[1].text = a.responsible
            row[2].text = a.task
            row[3].text = a.deadline.strftime("%d.%m.%Y") if a.deadline else "Не указан"

    doc.add_paragraph("")
    doc.add_paragraph(f"Протокол сформирован: {datetime.now().strftime('%d.%m.%Y %H:%M')}")

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def generate_pdf_html(meeting_id: int, db: Session) -> str:
    meeting, protocol, assignments = _get_data(meeting_id, db)
    rows = "".join(
        f"<tr><td>{i}</td><td>{a.responsible}</td><td>{a.task}</td>"
        f"<td>{a.deadline.strftime('%d.%m.%Y') if a.deadline else '—'}</td></tr>"
        for i, a in enumerate(assignments, 1)
    )
    summary_block = (
        f"<h2>I. КРАТКАЯ СВОДКА</h2><p>{protocol.summary}</p>"
        if protocol and protocol.summary
        else ""
    )
    assignments_block = (
        f"<h2>II. ПОРУЧЕНИЯ</h2>"
        f"<table><tr><th>№</th><th>Ответственный</th><th>Поручение</th><th>Срок</th></tr>{rows}</table>"
        if assignments
        else ""
    )
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<style>
  body {{ font-family: Arial, sans-serif; font-size: 12pt; margin: 2cm; color: #1a1a2e; }}
  h1 {{ text-align: center; font-size: 16pt; color: #2C5F7A; }}
  h2 {{ font-size: 13pt; margin-top: 20px; color: #2C5F7A; border-bottom: 2px solid #D1C9BC; padding-bottom: 4px; }}
  p {{ line-height: 1.6; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 10px; }}
  th, td {{ border: 1px solid #ccc; padding: 6px 8px; font-size: 11pt; text-align: left; }}
  th {{ background: #EEF2F7; font-weight: bold; }}
  .meta {{ color: #6B7280; font-size: 11pt; }}
  .footer {{ margin-top: 30px; font-size: 10pt; color: #9CA3AF; border-top: 1px solid #D1C9BC; padding-top: 10px; }}
</style>
</head>
<body>
<h1>ПРОТОКОЛ СОВЕЩАНИЯ</h1>
<p class="meta"><b>Наименование:</b> {meeting.title}</p>
<p class="meta"><b>Дата:</b> {meeting.date.strftime('%d.%m.%Y')}</p>
<p class="meta"><b>Администрация Камчатского края</b></p>
{summary_block}
{assignments_block}
<div class="footer">Протокол сформирован автоматически: {datetime.now().strftime('%d.%m.%Y %H:%M')}</div>
</body>
</html>"""
