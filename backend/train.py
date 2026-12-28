import json, joblib, random
from pathlib import Path
import pandas as pd
from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.metrics import classification_report, confusion_matrix

groups = {
    "Launch Website": "3 page site with contact|simple portfolio website|one page visiting card|basic whatsapp button|small brochure site|two pages and enquiry form|display menu and location only|personal homepage no login|Just a little portfolio and a way to call me|Need three pages for my band",
    "Business Website": "5 pages with maps|track analytics across 7 pages|corporate service website|basic integrations for leads|6 page company website|capture leads with analytics|five pages and enquiry booking|4 service pages plus home|Company needs analytics and a contact form|Seven pages with a map please",
    "Business Pro": "advanced SEO and CMS|premium animations|10 page website|advanced integrations|editorial CMS with analytics|12 pages custom UI|interactive premium brand|9 pages managed blog|Eleven pages and premium motion|CMS plus advanced SEO please",
    "E-commerce": "online shop with cart|sell products online|store with checkout|UPI product orders|online payment and cart|buy from catalogue|ecommerce shipping|shoping basket checkout|Sell my candles by card online|Accept orders for 20 products",
    "Custom Web Application": "login and database|SaaS portal|student dashboard|user accounts and API|custom workflow app|subscription platform|staff attendance tracking|registration and backend|Teachers log in to mark attendance|Customer portal with roles",
    "AI Automation": "AI chatbot|automate customer support|intelligent agents|LLM automation|AI document processing|bot for enquiries|automated ticket replies|extract emails with AI|Robot to answer leads|Use AI to sort mail",
    "Website Maintenance": "weekly backups|maintenance plan|patch existing website|ongoing support|security updates|monitor uptime|monthly website care|regular bug fixes|Keep site updated monthly|Backup my blog every Friday",
    "Website Redesign": "redesign current site|modernise existing UI|refresh our website|replace old layout|revamp website|migration and facelift|new look for existing pages|redo outdated site|Give old website a fresh design|Rework our current homepage",
    "Needs Clarification": "need help|what is cost|not sure yet|something like amazon|share details|call me pls|any solutions|want digital|How does this work|Have a vague idea",
}
frames = [
    "Our {} needs {} before March",
    "{} owner here. Can you quote for {}? No extras",
    "For a {}: {}. Budget 30k",
    "pls arrange {} project - {} asap",
    "We run a {}. Start with {}, expand next year",
    "{} team wants {} but no mobile app",
    "{} / {} under 1 lakh",
    "For my {}, is {} possible in two weeks?",
]
biz = "clinic garage school bakery cafe studio farm agency shop lab charity hotel factory college salon".split()


def train():
    random.seed(24)
    rows = []
    test = []
    for label, parts in groups.items():
        for j, scenario in enumerate(parts.split("|")):
            if j >= 8:
                test.append((scenario, label))
                continue
            for frame in random.sample(frames, 5):
                rows.append((frame.format(random.choice(biz), scenario), label, j))
    df = pd.DataFrame(rows, columns=["text", "label", "group"])
    df.to_csv("../data/training.csv", index=False)
    pd.DataFrame(test, columns=["text", "label"]).to_csv(
        "../data/challenge.csv", index=False
    )
    results = {}
    for name, clf in [
        ("logistic", LogisticRegression(C=4)),
        ("svm", LinearSVC(random_state=7)),
    ]:
        pipe = Pipeline(
            [
                (
                    "features",
                    FeatureUnion(
                        [
                            ("words", TfidfVectorizer(ngram_range=(1, 2))),
                            (
                                "chars",
                                TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)),
                            ),
                        ]
                    ),
                ),
                ("classifier", clf),
            ]
        )
        train = df[df.group < 6]
        valid = df[df.group >= 6]
        pipe.fit(train.text, train.label)
        results[name] = {
            "validation": classification_report(
                valid.label, pipe.predict(valid.text), output_dict=True, zero_division=0
            )
        }
        pipe.fit(df.text, df.label)
        x, y = zip(*test)
        pred = pipe.predict(x)
        results[name].update(
            challenge=classification_report(y, pred, output_dict=True, zero_division=0),
            labels=pipe.classes_.tolist(),
            matrix=confusion_matrix(y, pred).tolist(),
            errors=[[a, b, c] for a, b, c in zip(x, y, pred) if b != c],
        )
        results[name]["pipe"] = pipe
    best = max(results, key=lambda k: results[k]["validation"]["macro avg"]["f1-score"])
    joblib.dump(results[best]["pipe"], "intent.joblib")
    for v in results.values():
        del v["pipe"]
    results["selected"] = best
    Path("../data/evaluation/models.json").write_text(json.dumps(results, indent=2))
    print(
        best,
        results[best]["challenge"]["accuracy"],
        results[best]["challenge"]["macro avg"],
    )


if __name__ == "__main__":
    train()
