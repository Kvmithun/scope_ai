from io import BytesIO
from zipfile import ZipFile
import pymupdf, docx, os, csv
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    PageBreak,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.lib.styles import ParagraphStyle
from xml.sax.saxutils import escape

pdfmetrics.registerFont(TTFont("Noto", "NotoSans.ttf"))


def parse(name, b):
    ext = name.lower().split(".")[-1]
    if ext == "pdf" and b.startswith(b"%PDF"):
        with pymupdf.open(stream=b, filetype="pdf") as pdf:
            if pdf.needs_pass or len(pdf) > 50:
                raise ValueError
            pages = []
            for i, p in enumerate(pdf):
                t = p.get_text()
                if not t.strip():
                    try:
                        t = p.get_text(textpage=p.get_textpage_ocr(dpi=120, full=True))
                    except Exception:
                        raise RuntimeError(
                            "Scanned PDF needs Tesseract English OCR or a text copy."
                        )
                    if not t.strip():
                        raise ValueError
                pages.append(f"[Page {i + 1}] " + t)
            return "\n".join(pages), len(pages)
    if ext == "docx":
        with ZipFile(BytesIO(b)) as z:
            if (
                len(z.infolist()) > 500
                or sum(x.file_size for x in z.infolist()) > 30000000
            ):
                raise ValueError
        d = docx.Document(BytesIO(b))
        return "\n".join(
            [p.text for p in d.paragraphs]
            + [c.text for t in d.tables for r in t.rows for c in r.cells]
        ), None
    if ext == "txt" and b"\0" not in b:
        return b.decode("utf-8-sig"), None
    raise ValueError


def money(x):
    return "Assessment pending" if x is None else f"₹{x:,.2f}"


def sections(s):
    r, e = s["scope"], s["estimate"]
    show = lambda a: (
        ", ".join(
            dict((x.strip().casefold(), x.strip()) for x in a if x.strip()).values()
        )
        or "None recorded"
    )
    size = (
        f"Products {r['product_count'] or 'TBD'}"
        if r["shopping_cart"]
        else f"Pages {r['required_pages'] or 'TBD'}"
    )
    architecture = (
        "Use a product catalogue with variant and stock records. Create orders server-side, redirect to hosted checkout and reconcile signed gateway notifications before marking orders paid."
        if r["shopping_cart"] and r["payment_gateway"]
        else "Maintain stock and order records with a cart and staff-managed fulfilment. Confirm the checkout method before implementation."
        if r["shopping_cart"]
        else "Route appointment requests to clinic staff for manual confirmation. Collect minimal contact details and avoid medical history in the public form."
        if r.get("booking_mode") == "Manual enquiries"
        else "Validate slot availability on the server, reserve slots transactionally and send confirmations after booking."
        if r.get("booking_mode")
        else "Protect dashboard data with role checks, separate tenant records and validate subscription events against the billing provider."
        if "saas" in str(r["project_type"]).lower()
        else "Define API boundaries around "
        + show(r["required_features"])
        + " and validate permissions and data retention before selecting storage."
        if "Custom" in e["package"]
        else "Serve responsive content over HTTPS. "
        + (
            "Use managed publishing with restricted editor access."
            if r["cms_required"]
            else "Use cached pages and lightweight contact links. Validate enquiry forms server-side if selected."
        )
    )
    return {
        "Executive summary": s.get("summary")
        or s.get("summary_line")
        or r["business_description"]
        or s["title"],
        "Client": r["business_name"]
        or ("Synthetic demo client" if s.get("demo") else s["owner"]),
        "Business objectives": (
            r.get("objective") or "Confirm the primary outcome with the client."
        )
        + (
            " · Audience — " + r["target_customers"]
            if r.get("target_customers")
            else ""
        ),
        "Business requirements": f"{r.get('business_category') or ''} {r.get('location') or ''} · {r['industry'] or 'Industry open'} · {r['project_type'] or 'Category open'} · {size} · Requested deadline {r['deadline'] or 'TBD'}",
        "Functional scope": show(
            r["required_features"]
            + ([r["booking_mode"]] if r.get("booking_mode") else [])
            + ([r["seo_level"] + " SEO"] if r["seo_level"] else [])
            + r["integrations"]
            + [k.replace("_", " ") for k, v in r.items() if v is True]
        ),
        "Client budget": (
            money(r["budget_min"]) + " to " if r.get("budget_min") else ""
        )
        + money(r["budget_max"]),
        "Conditional budget shortfall": money(e.get("promotional_gap"))
        if e.get("promotional_gap") is not None
        else "Unconfirmed",
        "Regular budget shortfall": money(max(0, -e["difference"]))
        if e["difference"] is not None
        else "Unconfirmed",
        "Proposed solution": e["package"] + " · " + e["reason"],
        "Included deliverables": e["included"],
        "Proposed architecture": architecture,
        "Optional / future": show(r["optional_features"] + r["future_features"]),
        "Excluded requests": show(r["excluded_features"]),
        "Open questions": show(
            [x.replace("_", " ").capitalize() for x in r["missing_information"]]
            + r["contradictions"]
            + ["Confirm pricing for " + x for x in e["unknown"]]
        )
        if r["missing_information"] or r["contradictions"] or e["unknown"]
        else "Confirm content readiness, launch date and approval contact.",
        "Delivery planning": "The requested launch window depends on content, approvals and testing. Confirm feasibility before scheduling.",
        "Scope risks": show(
            e["risks"] + [x + " require assessment" for x in e["unknown"]]
        ),
        "Assumptions and exclusions": e["terms"],
        "Alternative": e["alternative"],
        "Next steps": "Validate outstanding requirements, confirm availability and obtain written technical and commercial approval.",
    }


def costs(e):
    return (
        [["Regular base", money(e["base"])]]
        + [
            [
                x["label"] + " × " + str(x["quantity"]),
                money(x["minimum"])
                + (" onwards" if not x["maximum"] else " to " + money(x["maximum"])),
            ]
            for x in e["items"]
        ]
        + [
            *[
                ["Optional " + x["label"], money(x["minimum"]) + " onwards"]
                for x in e.get("optional_items", [])
            ],
            ["Conditional base", money(e["offer_base"])]
            if e.get("conditional")
            else ["Promotion", "Unavailable"],
            ["Regular known minimum", money(e["regular"])],
            ["Known upper bound", money(e["maximum"])],
            [
                "Care / month",
                money(e["monthly"]) if e["monthly"] else "No tier selected",
            ],
        ]
        + (
            [
                [
                    "Conditional through " + e["expiry"],
                    money(e["conditional"]) + " minimum",
                ]
            ]
            if e["conditional"]
            else []
        )
        + [
            [k, money(v / 100)]
            for k, v in zip(
                ["Advance 50%", "Design 30%", "Pre-deployment 20%"],
                e["milestones_paise"],
            )
        ]
    )


def render(s):
    out = BytesIO()

    def p(t, size=11, color="#213454"):
        return Paragraph(
            escape(str(t)),
            ParagraphStyle(
                "n",
                fontName="Noto",
                fontSize=size,
                leading=size * 1.45,
                textColor=color,
                spaceAfter=7,
                keepWithNext=int(size == 13),
            ),
        )

    def footer(c, d):
        c.setFont("Noto", 9)
        c.setFillColorRGB(0.29, 0.29, 0.69)
        c.drawString(
            60,
            800,
            "CYNBIT    /    SCOPEAI                                    INDEPENDENT PROTOTYPE",
        )
        c.drawString(
            60,
            32,
            "Preliminary proposal   •   Subject to technical and commercial review.",
        )
        c.drawString(520, 32, str(d.page))

    a = [
        Spacer(1, 22),
        p("PROJECT PROPOSAL", 14, "#5446df"),
        p(s["title"], 26),
        p((s["scope"]["industry"] or "Project").title() + " · Discovery brief", 17),
        p(s["pid"] + "   /   " + s["date"]),
        p(sections(s)["Client"]),
        Spacer(1, 14),
    ]
    for k, v in sections(s).items():
        if k == "Proposed solution":
            a.extend([PageBreak(), p("Scope and delivery", 22)])
        if k not in ["Client", "Assumptions and exclusions", "Next steps"]:
            a.extend([p(k, 13, "#5446df"), p(v)])
    a.extend(
        [
            PageBreak(),
            p("Commercial estimate", 21),
            p(
                "INR • Milestones use the regular known minimum. Unpriced work remains open."
            ),
            Table(
                [[p(k, 10), p(v, 10)] for k, v in costs(s["estimate"])],
                [210, 240],
                style=TableStyle(
                    [("ROWBACKGROUNDS", (0, 0), (-1, -1), ["#eef0ff", "#ffffff"])]
                ),
            ),
            Spacer(1, 16),
            p("Assumptions and exclusions", 13, "#5446df"),
            p(s["estimate"]["terms"]),
            p("Next steps", 13, "#5446df"),
            p(sections(s)["Next steps"]),
            p(s["estimate"]["source"], 9),
        ]
    )
    SimpleDocTemplate(out, leftMargin=60, rightMargin=60).build(
        a, onFirstPage=footer, onLaterPages=footer
    )
    return out.getvalue()


def client_text(text):
    """Keep client-authored sections, excluding generated deliverables and pricing."""
    import re

    if re.search(r"(?i)scopeai", text) and re.search(
        r"(?i)preliminary proposal|project proposal", text
    ):
        sections = {
            "business requirements": "",
            "functional scope": "Required ",
            "client budget": "Client budget ",
            "optional / future": "Optional ",
            "excluded requests": "Exclude ",
        }
        result, page, active = [], "", False
        for raw in text.splitlines():
            line = raw.strip()
            m = re.match(r"^\[Page \d+\]", line)
            if m:
                page = m[0]
                active = False
            if line.lower() in sections:
                active = True
                result.append(page + " " + sections[line.lower()])
            elif line in (
                "Proposed solution",
                "Included deliverables",
                "Open questions",
                "Delivery planning",
                "Regular budget shortfall",
                "Conditional budget shortfall",
                "Scope risks",
                "Assumptions and exclusions",
                "Commercial estimate",
                "Proposed architecture",
                "Next steps",
                "Alternative",
                "Business objectives",
            ) or line.startswith(("Preliminary proposal", "CYNBIT")):
                active = False
            elif (
                active and line and line not in ("None recorded", "Assessment pending")
            ):
                result[-1] += " " + line
        return "\n".join(
            x
            for x in result
            if re.sub(
                r"\[Page \d+\]|Required |Optional |Exclude |Client budget ", "", x
            ).strip()
        )
    keep = True
    lines = []
    page = ""
    for raw in text.splitlines():
        line = raw.strip()
        m = re.match(r"^\[Page \d+\]", line)
        if m:
            page = m[0]
            line = line[m.end() :].strip()
        if re.match(
            r"^(?:client|customer|business|original|project) (?:requirements|request|brief|needs)\b|^requirements\b",
            line,
            re.I,
        ):
            keep = True
            line = line.split(":", 1)[1] if ":" in line else ""
        elif re.match(
            r"^(?:recommended package|proposed solution|suggested architecture|technical architecture|company (?:information|profile)|about us|pricing|package (?:descriptions?|features|details)|included deliverables|commercial estimate|cost breakdown|project proposal|preliminary proposal|payment milestones|terms and conditions)",
            line,
            re.I,
        ):
            keep = False
        if (
            keep
            and line
            and not re.match(
                r"^(?:page \d+|confidential|copyright|header:|footer:|©)", line, re.I
            )
        ):
            lines.append((page + " " + line).strip())
            page = ""
    return "\n".join(lines)
