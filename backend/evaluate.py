from flow import analyze
from pricing import Scope
from rag import Index, read
import os, time, joblib, json, asyncio
from pathlib import Path

os.environ["GROQ_API_KEY"] = ""


async def run():
    c = read("catalogue.json")
    idx = Index(c)
    model = joblib.load("intent.joblib")
    cases = []
    expected = [
        "E-commerce Website",
        "Business Website",
        "Custom Web Application",
        "Launch Website",
        "Custom Web Application",
        "Website redesign",
        "Needs Clarification",
        "E-commerce Website",
        "Launch Website",
        "Launch Website",
    ]
    known = [42998, 17999, 59999, 9999, 62498, 6998, None, 39999, 9999, 9999]
    for i, t in enumerate(read("../frontend/src/examples.json")):
        start = time.monotonic()
        a = await analyze(Scope(), t, "", idx, c, model)
        e = a["estimate"]
        cases.append(
            dict(
                case=i + 1,
                ms=round((time.monotonic() - start) * 1000, 1),
                expected=expected[i],
                actual=e["package"],
                price=e["regular"],
                expected_price=known[i],
                review=a["status"] == "Human review required",
            )
        )
    queries = {
        "checkout cart": "E-commerce Website",
        "authentication database": "Custom Web Application",
        "CMS analytics": "Business Pro",
        "rent tracking": "TenantEase",
        "maintenance backups": "maintenance",
        "automation agents": "AI agents",
    }
    hits = sum(
        any(target in d["fact"] for d in idx.search(q)) for q, target in queries.items()
    )
    result = dict(
        mode=idx.mode,
        package=sum(d["actual"] == d["expected"] for d in cases) / 10,
        pricing=sum(d["price"] == d["expected_price"] for d in cases) / 10,
        recall_at_3=hits / len(queries),
        review=sum(d["review"] for d in cases) / 10,
        mean_ms=sum(d["ms"] for d in cases) / 10,
    )
    print(result)
    Path("../data/evaluation/pipeline.json").write_text(
        json.dumps(dict(**result, cases=cases, queries=queries), indent=2)
    )


asyncio.run(run())
