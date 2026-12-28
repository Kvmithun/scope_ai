"""Verify the recorded synthetic Chromium run after frontend/consultation.mjs."""

from pathlib import Path
import json
import pymupdf
from documents import client_text, parse

root = Path(__file__).resolve().parent.parent / "data/evaluation"


def record(name, n):
    report = json.loads((root / f"{name}.json").read_text())
    assert len(report["turns"]) == n and report["restored"] and "error" not in report, (
        name
    )
    assert all(
        t["reply"] and "Confirm scope before committing" not in t["reply"]
        for t in report["turns"]
    )
    return report


def check():
    dental = record("dental", 6)
    moto = record("motorcycle", 7)
    r = dental["scope"]
    assert (
        r["industry"] == "Healthcare / Dental Services" and r["location"] == "Bangalore"
    )
    assert r["booking_mode"] == "Manual enquiries" and r["required_pages"] == 5
    assert r["budget_max"] == 15000 and r["deadline"] == "20 days"
    assert dental["estimate"]["package"] == "Business Website"
    assert record("restaurant", 2)["scope"]["shopping_cart"] is False
    assert record("saas", 1)["estimate"]["package"] == "Custom Web Application"
    assert "seller" in record("budget", 1)["turns"][0]["reply"]
    assert all(t["intent"] == "question" for t in record("consultation", 4)["turns"])
    assert record("payments", 2)["scope"]["payment_gateway"] is False
    for report in (moto, record("document", 1)):
        r, e = report["scope"], report["estimate"]
        assert (
            r["budget_max"] == 20000
            and r["product_count"] == 50
            and r["deadline"] == "30 days"
        )
        assert (
            r["payment_gateway"]
            and not r["whatsapp_automation"]
            and "WhatsApp automation" in r["optional_features"]
        )
        assert not r["seo_level"] and not r["contradictions"]
        assert e["regular"] == 39999 and e["regular_gap"] == 19999 and not e["items"]
        if e["conditional"] is not None:
            assert e["conditional"] == 24999 and e["promotional_gap"] == 4999
        assert (
            "25 extra products" in e["unknown"]
            and e["optional_items"][0]["minimum"] == 2999
        )
    md = [
        "# Browser transcripts",
        "Synthetic projects in Chromium. Groq indicates a validated model call. ScopeAI checks wording and supplies pricing locally. Local indicates no model call on that turn.",
    ]
    for name, report in [("dental", dental), ("motorcycle", moto)]:
        assert report["downloaded"]
        assert [t["intent"] for t in report["turns"]].count("proposal") == 1 and report[
            "turns"
        ][-1]["intent"] == "proposal"
        md.append("## " + report["title"])
        for t in report["turns"]:
            md.extend(
                [
                    "**Customer**  \n" + t["text"],
                    "**ScopeAI · "
                    + ("Groq" if t["used_groq"] else "Local")
                    + "**  \n"
                    + t["reply"],
                ]
            )
        pdf = root / f"{name}.pdf"
        with pymupdf.open(pdf) as d:
            assert all(
                0 <= b[0] < b[2] <= page.rect.width
                and 0 <= b[1] < b[3] <= page.rect.height
                for page in d
                for b in page.get_text("blocks")
            )
            text = " ".join(" ".join(page.get_text() for page in d).split())
            assert "₹" in text and "Requested deadline" in text
            print(name, len(d), "pages")
            if name == "motorcycle":
                assert all(
                    k in text.lower()
                    for k in (
                        "upi",
                        "card",
                        "30 days",
                        "₹20,000",
                        "₹19,999",
                        "25 extra products",
                        "whatsapp automation",
                    )
                )
                if report["estimate"]["conditional"]:
                    assert "₹4,999" in text
                brief = client_text(parse("proposal.pdf", pdf.read_bytes())[0])
                assert (
                    "₹39,999" not in brief
                    and "SEO" not in brief
                    and "₹30,000" not in text
                )
    (root / "Transcripts.md").write_text("\n\n".join(md) + "\n")


if __name__ == "__main__":
    check()
