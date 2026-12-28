from pathlib import Path
import json
from reportlab.pdfgen.canvas import Canvas
from docx import Document

briefs = json.loads(Path("../frontend/src/examples.json").read_text()) + [
    "I own a dental clinic in Bangalore. We need a five page website with an appointment request form that our team confirms manually, Google Maps, a WhatsApp contact button and basic SEO. Budget Rs 15000. Requested launch within 20 days.",
    "I own a motorcycle accessories shop and want to sell 50 products online. We need UPI and card payments. WhatsApp automation is optional. The maximum budget is Rs 20000. We want to launch within 30 days.",
]
for i, t in enumerate(briefs, 1):
    path = f"../data/samples/{i:02d}"
    Path(path + ".txt").write_text(t)
    d = Document()
    d.add_paragraph(t)
    d.save(path + ".docx")
    c = Canvas(path + ".pdf")
    c.setFont("Helvetica-Bold", 18)
    c.drawString(55, 770, "Synthetic brief %02d" % i)
    import textwrap

    c.setFont("Helvetica", 11)
    for j, line in enumerate(textwrap.wrap(t, 75)):
        c.drawString(55, 720 - 17 * j, line)
    c.save()
