import os, json, asyncio

os.environ.update(
    SEMANTIC="0",
    GROQ_API_KEY="",
    MONGODB_URI="",
    APP_ENV="test",
    ADMIN_EMAIL="admin@example.com",
    ADMIN_PASSWORD="test-only-password",
)
import pytest, pymupdf
from fastapi.testclient import TestClient
from main import create, Store
from flow import extract, clarify
from pricing import *
from rag import Index, read
from documents import parse
from pathlib import Path

c = read("catalogue.json")
examples = read("../frontend/src/examples.json")


def calc(t):
    r = extract(Scope(), t)
    clarify(r)
    return estimate(r, c, *recommend(r))


@pytest.mark.parametrize("n,i", list(enumerate([3, 1, 4, 0, 4, 5, 7, 3, 0, 0])))
def test_package(n, i):
    assert recommend(extract(Scope(), examples[n]))[0] == i


@pytest.mark.parametrize(
    "t,n",
    [("5k", 5000), ("1 lakh", 100000), ("1.5 lakh", 150000), ("Rs 30,000", 30000)],
)
def test_budget(t, n):
    assert extract(Scope(), t).budget_max == n


def test_pricing():
    e = calc(examples[0])
    assert e["regular"] == 42998 and e["conditional"] == 27998 and e["maximum"] == None
    assert (
        len(e["items"]) == 1
        and sum(e["milestones_paise"]) == 4299800
        and e["unknown"] == ["25 extra products"]
    )
    assert calc(examples[3])["items"] == []
    assert calc("15 pages")["regular"] == 32249


def test_expiry():
    assert estimate(Scope(), c, 0, "", date(2027, 2, 1))["conditional"] == None


def test_context():
    r = extract(Scope(), "clothing shop website")
    assert clarify(r) == "shopping_cart"
    r = extract(r, "purchase directly")
    assert clarify(r) == "product_count"
    assert extract(r, "Around 60.", clarify(r)).product_count == 60
    assert extract(r, "actually 20 products").product_count == 20
    assert extract(Scope(), examples[7]).contradictions
    assert extract(Scope(), examples[8]).payment_gateway == None
    assert "discount" not in str(extract(Scope(), examples[9]))


@pytest.mark.parametrize("ext", ["txt", "pdf", "docx"])
def test_docs(ext):
    t, n = parse("sample." + ext, Path("../data/samples/01." + ext).read_bytes())
    assert "50 products" in t
    if ext == "pdf":
        assert n == 1 and "Page 1" in t


def test_retrieval():
    index = Index(c)
    assert "E-commerce" in index.search("checkout cart")[0]["fact"]
    assert not index.search("zzzqzx")


@pytest.fixture
def client():
    with TestClient(create(Store(path=":memory:"))) as client:
        yield client


def auth(b, email="a@example.com", mode="register"):
    v = b.post(
        "/api/auth/" + mode, json=dict(email=email, password="test-only-password")
    )
    b.headers["Authorization"] = "Bearer " + v.json()["token"]


def test_flow(client):
    b = client
    assert b.get("/api/sessions").status_code in (401, 403)
    auth(b)
    assert b.get("/api/admin/leads").status_code == 403
    p = "/api/sessions/" + b.post("/api/sessions").json()["sid"]
    assert (
        b.post(p + "/upload", files={"file": ("wrong.pdf", b"no")}).status_code == 422
    )
    v = b.post(p + "/chat", json={"text": examples[0]})
    assert v.status_code == 200, v.text
    assert b.get(p).json()["messages"][0]["text"] == examples[0]
    pid = b.post(p + "/proposal").json()["current"]
    url = "/api/proposals/" + pid + "/pdf"
    pdf = pymupdf.open(stream=b.get(url).content, filetype="pdf")
    assert "₹42,998" in pdf[-1].get_text()
    auth(b, "b@example.com")
    assert b.get(p).status_code == b.get(url).status_code == 404
    auth(b, "admin@example.com", "login")
    assert b.get("/api/admin/leads").json()
    assert b.delete(p).status_code == 200


def test_rate(client):
    for _ in range(21):
        r = client.post("/api/auth/login", json={})
    assert r.status_code == 429


def test_failure(client, monkeypatch):
    auth(client)
    sid = client.post("/api/sessions").json()["sid"]

    async def fail(s):
        raise RuntimeError

    monkeypatch.setenv("GROQ_API_KEY", "mock")
    monkeypatch.setattr("flow.groq", fail)
    assert (
        client.post("/api/sessions/" + sid + "/chat", json={"text": "hi"}).status_code
        == 502
    )
    assert client.get("/api/sessions/" + sid).json()["messages"] == []


def test_versioned_exports(client):
    auth(client)
    sid = client.post("/api/sessions").json()["sid"]
    p = "/api/sessions/" + sid
    first = client.post(
        p + "/upload",
        files={"file": ("brief.docx", Path("../data/samples/02.docx").read_bytes())},
    ).json()
    assert first["document_count"] == 1
    pid = client.post(p + "/proposal").json()["current"]
    for fmt in ["BRD", "SRS", "csv", "json", "email", "preview"]:
        out = client.get("/api/proposals/" + pid + "/" + fmt)
        assert out.status_code == 200 and out.content
    first["scope"]["required_pages"] = 10
    assert (
        client.put("/api/requirements/" + sid, json={"scope": first["scope"]}).json()[
            "estimate"
        ]["package"]
        == "Business Pro"
    )
    assert client.get("/api/proposals/" + pid + "/json").json()["required_pages"] == 5
    assert (
        client.put(
            "/api/requirements/" + sid, json={"scope": first["scope"], "override": 2}
        ).status_code
        == 403
    )


def test_review(client):
    auth(client)
    sid = client.post("/api/sessions").json()["sid"]
    client.post("/api/sessions/" + sid + "/chat", json={"text": examples[3]})
    client.post("/api/sessions/" + sid + "/proposal")
    auth(client, "admin@example.com", "login")
    for stage in ["Approved", "Rejected"]:
        assert (
            client.patch("/api/admin/leads/" + sid, params={"stage": stage}).json()[
                "stage"
            ]
            == stage
        )
    assert (
        client.put(
            "/api/admin/catalogue",
            json=dict(
                index=0,
                regular=12000,
                offer=9000,
                includes="3 pages",
                availability="Exhausted",
            ),
        ).json()["version"]
        == 2
    )
    assert client.get("/api/sessions/" + sid).json()["estimate"]["conditional"] == None
    assert client.post("/api/sessions/" + sid + "/proposal").status_code == 409


def test_groq_validation(monkeypatch):
    import flow
    from types import SimpleNamespace as NS

    calls = []

    class Mock:
        def __init__(self, **kw):
            self.chat = NS(completions=self)

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def create(self, **kwargs):
            calls.append(kwargs)
            value = (
                "broken"
                if len(calls) == 1
                else '{"scope":{"required_pages":3},"question":"Budget?"}'
            )
            return NS(choices=[NS(message=NS(content=value))])

    monkeypatch.setattr(flow, "AsyncGroq", Mock)
    result = asyncio.run(flow.groq(dict(r=Scope(), refs=[], text="3 pages")))
    assert len(calls) == 2 and result.scope.required_pages == 3


def test_duplicate_and_invalid_login(client):
    auth(client)
    assert (
        client.post(
            "/api/auth/register",
            json={"email": "a@example.com", "password": "temporary"},
        ).status_code
        == 409
    )
    assert (
        client.post(
            "/api/auth/login", json={"email": "a@example.com", "password": "different"}
        ).status_code
        == 401
    )
    assert client.get("/api/health").json()["ai"] == "Offline rules"


def test_skips():
    r = extract(Scope(), "website with 7 pages, analytics and CMS. No WhatsApp")
    assert r.whatsapp_integration is False
    assert clarify(r) == "budget_max"
    extract(r, "skip", "budget_max")
    assert clarify(r) == "deadline"
    assert calc("10 page website with advanced SEO and CMS")["items"] == []
    assert calc("restaurant website with Growth Care")["monthly"] == 999


def test_corrected_project(client):
    auth(client)
    p = "/api/sessions/" + client.post("/api/sessions?demo=true").json()["sid"]
    for text in [
        "I own a motorcycle accessory store. I selected Launch Website but need e-commerce with 50 products, UPI and card payments, WhatsApp automation for orders. My budget is ₹30,000.",
        "My maximum budget is now ₹20,000. WhatsApp automation is optional. I want to launch within 30 days.",
        "Can you suggest a cheaper alternative?",
        "Generate my preliminary proposal.",
    ]:
        response = client.post(p + "/chat", json={"text": text})
        assert response.status_code == 200, response.text
    s = client.get(p).json()
    r, e = s["scope"], s["estimate"]
    assert (r["budget_max"], r["budget_min"], r["deadline"]) == (20000, None, "30 days")
    assert (
        "WhatsApp automation" in r["optional_features"] and not r["whatsapp_automation"]
    )
    assert e["regular"] == 39999 and e["difference"] == -19999 and not e["items"]
    assert e["package"] == "E-commerce Website" and "25 extra products" in e["unknown"]
    assert e["budget"] == "Over budget" and e["readiness"] == "Preliminary only"
    assert (
        s["intent"] == "proposal" and len(set(m["reply"] for m in s["messages"])) == 4
    )
    assert "Launch Website" in s["messages"][2]["reply"]
    pid = client.post(p + "/proposal").json()["current"]
    with pymupdf.open(
        stream=client.get("/api/proposals/" + pid + "/pdf").content, filetype="pdf"
    ) as pdf:
        content = " ".join(page.get_text() for page in pdf)
        content = " ".join(content.split())
        for item in [
            "₹20,000",
            "₹19,999",
            "30 days",
            "25 extra products",
            "WhatsApp automation",
        ]:
            assert item in content
        assert "₹30,000" not in content


def test_scope_metrics():
    from conversation import describe

    r = Scope(
        shopping_cart=True,
        authentication=True,
        admin_dashboard=True,
        project_type="Commerce",
        budget_max=20000,
        deadline="30 days",
        product_count=50,
        payment_gateway=False,
        contradictions=["Payment conflict"],
    )
    clarify(r)
    e = estimate(r, c, *recommend(r))
    describe(r, e, c)
    assert e["completeness"] < 100 and e["package"] == "E-commerce Website"
    assert "required_pages" not in r.missing_information


def test_reference_filter():
    from documents import client_text

    assert (
        client_text(
            "Project proposal\nPackage descriptions\nCMS\nClient requirements:\n5 pages\nPricing table\n₹50000\nSuggested architecture\nlogin"
        )
        == "5 pages"
    )
    assert not client_text("ScopeAI\nPreliminary proposal\nLogin and CMS")


@pytest.mark.parametrize(
    "text",
    ["Generate my proposal", "Proceed with the proposal", "I confirm my requirements"],
)
def test_proposal_intent(text):
    from conversation import intent

    assert intent(text) == "proposal"


def test_correction_over_document(client):
    auth(client)
    sid = client.post("/api/sessions").json()["sid"]
    path = "/api/sessions/" + sid
    assert (
        client.post(
            path + "/upload",
            files={"file": ("store.pdf", Path("../data/samples/01.pdf").read_bytes())},
        ).status_code
        == 200
    )
    updated = client.post(
        path + "/chat",
        json={
            "text": "My maximum budget is now ₹20,000. WhatsApp automation is optional. I want to launch within 30 days."
        },
    ).json()
    assert (
        updated["scope"]["budget_max"] == 20000
        and updated["estimate"]["regular"] == 39999
    )
    assert updated["scope"]["deadline"] == "30 days"
    assert updated["estimate"]["unknown"] == ["25 extra products"]
    assert updated["estimate"]["completeness"] == 100
    assert updated["estimate"]["compatibility"] == "Assessment needed"
    assert updated["estimate"]["readiness"] == "Preliminary only"
    assert client.get(path).json()["scope"] == updated["scope"]


def test_after_completion(client):
    auth(client)
    path = "/api/sessions/" + client.post("/api/sessions").json()["sid"]

    def chat(t):
        return client.post(path + "/chat", json={"text": t}).json()

    chat("Website with 3 pages budget 30k in 30 days")
    assert "₹9,999" in chat("How much does it cost?")["reply"]
    assert chat("Add analytics")["estimate"]["package"] == "Business Website"
    assert chat("Remove analytics")["estimate"]["package"] == "Launch Website"
    assert chat("What does this include?")["scope"]["budget_max"] == 30000


def new_project(client):
    auth(client)
    return "/api/sessions/" + client.post("/api/sessions?demo=true").json()["sid"]


def say(client, p, text, **kwargs):
    res = client.post(p + "/chat", json=dict(text=text, **kwargs))
    assert res.status_code == 200, res.text
    return res.json()


def test_dental_question(client):
    p = new_project(client)
    s = say(
        client,
        p,
        "I own a dental clinic in Bangalore and want a website. Can you help me?",
    )
    assert s["scope"]["industry"] == "Healthcare / Dental Services"
    assert s["title"] == "Dental Clinic Website"
    assert 0 < s["estimate"]["completeness"] < 100
    assert "?" in s["reply"] and "Confirm scope" not in s["reply"]
    s = say(
        client,
        p,
        "I need five pages and patients should request appointments. I confirm them manually.",
    )
    assert (
        s["scope"]["required_pages"] == 5
        and s["scope"]["booking_mode"] == "Manual enquiries"
    )
    assert "product_count" not in s["scope"]["missing_information"]


def test_delivery_guards(client):
    p = new_project(client)
    kw = dict(request_id="duplicate-123", revision=0)
    say(client, p, "Restaurant website for 30k", **kw)
    say(client, p, "My budget is ₹20,000", revision=1)
    s = say(client, p, "Restaurant website for 30k", **kw)
    assert len(s["messages"]) == 2 and s["scope"]["budget_max"] == 20000
    assert (
        client.post(p + "/chat", json=dict(text="Old", revision=0)).status_code == 409
    )
    assert client.get(p).json()["scope"] == s["scope"]


def test_budget_scenario(client):
    p = new_project(client)
    s = say(
        client,
        p,
        "I need an e-commerce website for twenty products. My budget is ₹20,000.",
    )
    assert s["scope"]["product_count"] == 20
    a = say(client, p, "What if I increase my budget to ₹50,000?")
    assert a["scope"] == s["scope"] and "50,000" in a["reply"]
    client.post(p + "/proposal")
    assert say(client, p, "I can spend ₹50,000 now.")["current"] is None
    assert client.get(p).json()["scope"]["budget_max"] == 50000


def test_restaurant_negation(client):
    p = new_project(client)
    say(client, p, "I own a restaurant and need a website.")
    s = say(
        client,
        p,
        "I only want a digital menu and WhatsApp enquiries. I don't want online orders or payments.",
    )
    assert not s["scope"]["shopping_cart"] and s["scope"]["payment_gateway"] is False
    assert s["estimate"]["package"] != "E-commerce Website"


def test_proposal_document(client):
    from documents import client_text

    p = new_project(client)
    say(
        client,
        p,
        "I need an e-commerce website with 50 products, UPI and card payments, WhatsApp automation. Budget 30k.",
    )
    s = say(
        client,
        p,
        "Actually my maximum budget is ₹20,000. Make WhatsApp automation optional.",
    )
    e = s["estimate"]
    assert (e["regular_gap"], e["promotional_gap"]) == (19999, 4999)
    assert e["optional_items"][0]["minimum"] == 2999
    pid = client.post(p + "/proposal").json()["current"]
    contents = client.get("/api/proposals/" + pid + "/pdf").content
    brief = client_text(parse("proposal.pdf", contents)[0])
    assert (
        "20,000" in brief
        and "39,999" not in brief
        and "25 extra" not in brief
        and "architecture" not in brief.lower()
    )


def test_provider_limit_once(client, monkeypatch):
    import flow, httpx, groq

    p = new_project(client)
    before = say(client, p, "I need a restaurant website")
    calls = []

    class Limited:
        def __init__(self, **kw):
            self.chat = self.completions = self

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def create(self, **kw):
            calls.append(1)
            raise groq.RateLimitError(
                "limit",
                response=httpx.Response(
                    429,
                    headers={"retry-after": "17"},
                    request=httpx.Request("POST", "https://example.com"),
                ),
                body=None,
            )

    monkeypatch.setenv("GROQ_API_KEY", "mock")
    monkeypatch.setattr(flow, "AsyncGroq", Limited)
    response = client.post(p + "/chat", json={"text": "What is a CMS?"})
    assert response.status_code == 429 and response.headers["retry-after"] == "17"
    assert calls == [1] and "not saved" in response.json()["detail"]
    assert client.get(p).json()["messages"] == before["messages"]


def test_unsupported_suggestions():
    from memory import merge

    r = merge(
        Scope(),
        Scope(
            seo_level="Basic",
            maintenance_required=True,
            required_pages=3,
            care="Growth",
            product_count=25,
        ),
        "I sell motorcycle accessories online",
        "",
    )
    assert not any(
        [r.seo_level, r.maintenance_required, r.care, r.required_pages, r.product_count]
    )
    assert r.industry == "Automotive Retail"
    assert (
        merge(
            r, Scope(business_description="Actually 20k"), "Actually 20k", ""
        ).business_description
        == r.business_description
    )


def test_marketplace(client):
    p = new_project(client)
    first = say(client, p, "I want a website like Amazon for ₹5,000.")
    assert first["estimate"]["regular"] is None and "other sellers" in first["reply"]
    s = say(
        client,
        p,
        "I need a marketplace with user login and seller dashboards. My budget is ₹5,000.",
    )
    assert (
        s["estimate"]["package"] == "Custom Web Application"
        and "no checkout" in s["reply"]
    )
    assert s["estimate"]["unknown"] and s["title"] == "Online Marketplace"


def test_technical_and_exclusions(client):
    p = new_project(client)
    s = say(client, p, "I need a website with online payments and WhatsApp automation.")
    for text in [
        "What is a CMS?",
        "Do I really need a database?",
        "Can you explain payment gateway integration?",
    ]:
        assert say(client, p, text)["scope"] == s["scope"]
    s = say(client, p, "Can we remove WhatsApp automation?")
    assert "WhatsApp automation" in s["scope"]["excluded_features"]
    assert s["scope"]["payment_gateway"]
    s = say(client, p, "I changed my mind. I don't need payments anymore.")
    assert not s["scope"]["payment_gateway"] and not s["estimate"]["items"]


def test_filtered_routing(client):
    s = say(client, new_project(client), examples[9])
    assert s["estimate"]["package"] == "Launch Website"
    assert "discount" not in str(s["scope"])


def test_combined_brief(client):
    p = new_project(client)
    s = say(
        client,
        p,
        "I need an e-commerce website with 50 products and UPI and card payments. Make WhatsApp automation optional. Budget 20k.",
    )
    assert s["scope"]["payment_gateway"] and not s["scope"]["whatsapp_automation"]
    assert s["estimate"]["regular"] == 39999


def test_gym_five_turn_business_flow(client):
    p = new_project(client)
    turns = [
        "Hey, I own a small gym in Bangalore and I'm planning to build a website for my business. Can you help me with that?",
        "I want people to explore my gym facilities, check membership plans, view trainer profiles and book a free trial session. I also want customers to contact us through WhatsApp.",
        "My budget is around ₹15,000, and I want to launch within 25 days. However, I'm not sure whether I should include online membership payments. What would you recommend for a small gym like mine?",
        "I don't have any technical knowledge about CMS. Recommend whatever is suitable for my business. I need five pages: Home, About Us, Membership Plans, Trainers and Contact. Let's postpone online payments for now. Can you explain which package suits me and how much it will cost?",
        "I want to retain all five pages. I don't require a CMS or online payments currently. Free trial bookings should be submitted through a simple enquiry form, and my staff will manually confirm them through WhatsApp. Please confirm the exact recommended package, regular price, promotional price, additional charges and budget difference. Then generate my preliminary proposal.",
    ]
    for text in turns:
        result = say(client, p, text)
    scope, estimate = result["scope"], result["estimate"]
    assert result["title"] == "Gym Website - Bangalore"
    assert scope["industry"] == "Fitness"
    assert scope["location"] == "Bangalore"
    assert scope["required_pages"] == 5
    assert scope["cms_required"] is False
    assert scope["payment_gateway"] is False
    assert estimate["package"] == "Business Website"
    assert estimate["regular"] == 17999
    assert estimate["conditional"] == 9999
    assert estimate["items"] == []
    assert estimate["regular_gap"] == 2999
    assert estimate["promotional_gap"] == 0
    assert result["intent"] == "proposal"
    assert result["current"]


def test_semantic_confirmation_requires_user_action(client, monkeypatch):
    import flow

    p = new_project(client)

    async def classify(state):
        return flow.Answer(
            intent="confirmation",
            scope=Scope(required_pages=5),
            question="When would you like to launch?",
            answer="You need five pages.",
        )

    monkeypatch.setattr(flow, "groq", classify)
    monkeypatch.setenv("GROQ_API_KEY", "mock")
    s = say(client, p, "I need five pages with Google Maps and basic SEO.")
    assert s["intent"] == "update" and s["scope"]["required_pages"] == 5
    assert "proposal" not in s["reply"].lower() and not s["versions"]


def test_replayed_upload_and_stale_edit(client):
    p = new_project(client)
    path = p + "/upload?revision=0&request_id=upload-123"
    files = {
        "file": ("requirements.txt", b"I need a restaurant website. Budget Rs 30000.")
    }
    first = client.post(path, files=files).json()
    latest = say(client, p, "My maximum budget is now 20k.")
    result = client.post(path, files=files).json()
    assert (
        result["scope"]["budget_max"] == 20000
        and result["messages"] == latest["messages"]
    )
    assert len(result["docs"]) == 1
    assert (
        client.put(
            "/api/requirements/" + result["sid"],
            json={"revision": 1, "scope": first["scope"]},
        ).status_code
        == 409
    )
