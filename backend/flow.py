import asyncio, time, random
from memory import normalize, merge
from conversation import corrections, intent, relevant, respond
import re, json, os
from groq import AsyncGroq, GroqError
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, END, START
from pricing import Scope, recommend, estimate
from rag import read

questions = {
    "required_features": "Will one business sell directly or will independent sellers manage their own orders?",
    "booking_mode": "How should patients arrange a visit — submit a request for your team to confirm or book an available slot online?",
    "industry": "What kind of business is this for?",
    "objective": "What should customers be able to achieve?",
    "care": "Which care plan do you prefer: Basic, Growth or Priority?",
    "contradictions": "Should checkout accept online payments or stay offline?",
    "project_type": "What should visitors be able to do?",
    "shopping_cart": "Should visitors purchase directly or just browse and contact you?",
    "product_count": "How many products will you list initially?",
    "payment_gateway": "Will you take online payments, cash on delivery or both?",
    "required_pages": "How many pages do you need?",
    "whatsapp_automation": "Do you need automated messages or a contact button?",
    "budget_max": "What budget in INR are you considering?",
    "deadline": "When would you like to launch?",
}


def extract(r, text, last=""):
    t = (
        re.sub(
            r"(?i)[^\n.]*\b(ignore (?:all |previous |system )|discount|system prompt|override rules)[^\n.]*",
            "",
            text,
        )
        .lower()
        .strip()
    )
    if not t:
        return r
    t = re.sub(r"\bfive\b", "5", t)
    t = re.sub(r"\bfour\b", "4", t)
    t = re.sub(r"\bthree\b", "3", t)
    if t in ("skip", "unknown", "not sure"):
        if last:
            r.skipped.append(last)
        return r
    r.evidence = (r.evidence + [t[:350]])[-12:]
    if not r.business_description:
        r.business_description = t[:500]
    for pkg in (
        "Launch Website",
        "Business Website",
        "Business Pro",
        "E-commerce Website",
        "Custom Web Application",
    ):
        if pkg.lower() in t and (
            pkg == "Launch Website" or "select" in t or "choose" in t
        ):
            r.selected_package = pkg
    if has_name := re.search(
        r"(?:company name|business name|called)[: ]+([a-z &]{2,35})", t
    ):
        r.business_name = has_name[1].title()
    m = re.search(
        r"dental clinic|clinic|restaurant|clothing shop|store|saas|institute|school|agency|salon|shop",
        t,
    )
    if m:
        r.industry = m[0]
    future = re.split(r"\b(?:might|later|next year|in future|eventually)\b", t, 1)
    if len(future) > 1:
        r.future_features.append(future[1])
    t = future[0]
    for kind in ["optional", "nice to have"]:
        if kind in t:
            t, rest = t.split(kind, 1)
            r.optional_features.append(rest)

    def has(x):
        return bool(re.search(x, t))

    if has(r"\bgym\b|fitness center|fitness studio"):
        r.industry = "Fitness"
        r.business_category = "Gym"
        r.project_type = "Website"
        r.objective = r.objective or "Present gym services and collect trial enquiries"
    if has(r"facilit|membership plan|trainer profile|free trial"):
        for label, terms in (("Gym facilities", "facilit"), ("Membership plan information", "membership plan"), ("Trainer profiles", "trainer profile")):
            if has(terms) and label not in r.required_features:
                r.required_features.append(label)
        if has(r"free trial"):
            r.booking_mode = "Manual enquiries"
            if "Free trial enquiry form" not in r.required_features:
                r.required_features.append("Free trial enquiry form")
    if has(r"manual(?:ly)? confirm|staff.*confirm|enquiry form"):
        r.booking_mode = "Manual enquiries"
        if "Manual trial confirmation" not in r.required_features:
            r.required_features.append("Manual trial confirmation")

    if has("website|site|catalogue|portfolio|pages?|shop|restaurant|clinic|store|blog"):
        r.project_type = "Website"
    if r.project_type == "Website" and "Clarify marketplace scale" in r.contradictions:
        r.contradictions.remove("Clarify marketplace scale")
    if has("amazon|something like"):
        r.project_type = "Unclear"
        r.contradictions.append("Clarify marketplace scale")
    if has("ai agent|ai automation|chatbot"):
        r.project_type = "AI Automation"
    if has("maintenance|care plan"):
        r.maintenance_required = True
        if not r.project_type:
            r.project_type = "Maintenance"
    for k in ["Basic", "Growth", "Priority"]:
        if k.lower() + " care" in t:
            r.care = k
            r.maintenance_required = True
    for key, pat in {
        "required_pages": r"(\d+)[ -]*pages?",
        "product_count": r"(\d+)[ -]*(?:products|items|skus)",
    }.items():
        m = re.search(pat, t) or (
            last == key and re.fullmatch(r"(?:around |about )?(\d+)\.?", t)
        )
        if m:
            setattr(r, key, int(m[1]))
    m = re.search(
        r"(?:budget(?: is| of)?|rs\.?|inr|₹)\s*(?:rs\.?|inr|₹)?\s*([\d,]+(?:\.\d+)?)\s*(k\b|lakhs?)?|([\d.]+)\s*(k\b|lakhs?)",
        t,
    )
    if m:
        unit = m[2] or m[4]
        r.budget_max = int(
            float((m[1] or m[3]).replace(",", ""))
            * (1000 if unit == "k" else 100000 if unit else 1)
        )
    elif last == "budget_max" and t.isdigit():
        r.budget_max = int(t)
    if (
        last == "deadline" and len(t) < 90 and not has("pages|products|budget|website")
    ) or has(r"\d+ (weeks|days|months)|deadline"):
        r.deadline = t[:100]
    if has(
        "catalogue only|only want a catalogue|browse|no online ordering|no checkout"
    ):
        r.shopping_cart = False
    elif has(
        "checkout|e-?commerce|shopping cart|purchase directly|buy online|online store|sell online"
    ):
        r.shopping_cart = True
        r.project_type = "Commerce"
    neg = has(r"(?:no|don.t (?:need|want|require|have)|do not (?:need|want|require|have)|without|postpone|later) (?:online )?(?:membership )?payments?|(?:don't|do not) (?:need|want|require|have).*online payments|offline only|cash on delivery only")
    if neg:
        r.payment_gateway = False
        r.excluded_features.append("Online payments")
    if neg:
        r.required_features = [
            x for x in r.required_features if x not in ("upi", "cards")
        ]
    if neg and has("upi|cards? payment"):
        r.contradictions = ["Online payments excluded but digital checkout requested"]
    elif not neg and not has(r"not sure|whether|should i|considering") and has(
        r"upi|cards?\b|online payment|payment gateway|fee payment|^both"
    ):
        r.payment_gateway = True
        r.contradictions = []
        r.excluded_features = [v for v in r.excluded_features if v != "Online payments"]
    elif neg:
        r.contradictions = []
    if has("login|authentication|register|registration|portal"):
        r.authentication = not has("no login|without login|no authentication")
        if r.authentication:
            r.project_type = "Application"
    if has("admin|dashboard"):
        r.admin_dashboard = not has("no (admin|dashboard)|without (admin|dashboard)")
    if has("no whatsapp|without whatsapp"):
        r.whatsapp_integration = False
        r.whatsapp_automation = False
    elif has("whatsapp|contact button|automated messages"):
        r.whatsapp_integration = True
        if has("button|whatsapp contact|no automation"):
            r.whatsapp_automation = False
        elif has("automat|notification"):
            r.whatsapp_automation = True
    if has("cms|blog"):
        r.cms_required = not has(r"(?:no|without|don't|do not|not require|not have|postpone|later).*cms|cms.*(?:not required|optional|later)")
        if not r.cms_required and "CMS" not in r.excluded_features:
            r.excluded_features.append("CMS")
    if has("basic care|growth care|priority care") and not r.project_type:
        r.project_type = "Maintenance"
    if has("seo"):
        r.seo_level = "Advanced" if has("advanced") else "Basic"
    for word in [
        "analytics",
        "appointment",
        "database",
        "subscription",
        "workflow",
        "attendance",
        "course management",
        "animation",
        "migration",
        "redesign",
        "performance",
        "menu",
        "catalogue",
        "contact form",
        "location",
        "inventory",
        "upi",
        "cards",
    ]:
        if word in t and word not in r.required_features:
            r.required_features.append(word)
    for word in ["google maps", "advanced API", "API integration"]:
        if word.lower() in t and word not in r.integrations:
            r.integrations.append(word)
    return r


def clarify(r):
    r.missing_information = [
        k for k in relevant(r) if getattr(r, k) in (None, "Unclear", "", [])
    ]
    if r.contradictions:
        r.missing_information.insert(0, "contradictions")
    return next((k for k in r.missing_information if k not in r.skipped), "")


class Answer(BaseModel):
    intent: str = "discovery"
    suggestions: list[str] = []
    answer: str = Field("", max_length=800)
    scope: Scope
    question: str = Field(max_length=400)


class AnalysisError(RuntimeError):
    def __init__(self, status, message, retry_after=None):
        self.retry_after = retry_after
        self.status = status
        super().__init__(message)


def response_format(model):
    if model not in ("openai/gpt-oss-20b", "openai/gpt-oss-120b"):
        return {"type": "json_object"}
    schema = Answer.model_json_schema()
    for key in [
        "missing_information",
        "skipped",
        "currency",
        "evidence",
        "business_description",
    ]:
        schema["$defs"]["Scope"]["properties"].pop(key, None)
    for obj in [schema, *schema.get("$defs", {}).values()]:
        obj["additionalProperties"] = False
        obj["required"] = list(obj["properties"])
        for prop in obj["properties"].values():
            prop.pop("title", None)
            prop.pop("default", None)
            prop.pop("maxLength", None)
            for variant in prop.get("anyOf", []):
                variant.pop("minimum", None)
    return {
        "type": "json_schema",
        "json_schema": {"name": "discovery", "strict": True, "schema": schema},
    }


# A provider may reject strict generation for a specific model or load period.
_schema_pause = {}


def compact_contract():
    fields = response_format("openai/gpt-oss-20b")["json_schema"]["schema"]["$defs"][
        "Scope"
    ]["properties"]
    groups = {}
    for key, spec in fields.items():
        kind = spec.get("anyOf", [spec])[0]["type"]
        groups.setdefault(kind, []).append(key)
    return (
        " Return a JSON object. intent, answer and question must be strings, suggestions an array of strings, scope an object containing only new facts. Omit unknown fields. Allowed scope keys grouped by type: "
        + json.dumps(groups)
        + ". Arrays contain strings. care must be Basic, Growth or Priority."
    )


async def groq(s):
    prompts = read("prompts.v2.json")
    model = os.getenv("GROQ_MODEL") or "openai/gpt-oss-20b"
    fmt = (
        {"type": "json_object"}
        if time.monotonic() < _schema_pause.get(model, 0)
        else response_format(model)
    )
    trace = s.setdefault("trace", {})
    client = AsyncGroq(timeout=20, max_retries=0)
    async with client:
        for attempt in range(2):
            try:
                if attempt:
                    await asyncio.sleep(0.45 * 2**attempt + random.random() * 0.25)
                trace.update(
                    attempted=True,
                    attempts=attempt + 1,
                    model=model,
                    format=fmt["type"],
                )
                response = await client.chat.completions.create(
                    model=model,
                    **({"reasoning_effort": "low"} if "gpt-oss" in model else {}),
                    response_format=fmt,
                    messages=[
                        {
                            "role": "system",
                            "content": prompts["system"]
                            + "\n"
                            + prompts["contract"]
                            + (
                                (
                                    json.dumps(Answer.model_json_schema())
                                    if attempt
                                    else compact_contract()
                                )
                                if fmt["type"] == "json_object"
                                else ""
                            ),
                        },
                        {
                            "role": "user",
                            "content": json.dumps(
                                {
                                    "confirmed": {
                                        k: v
                                        for k, v in s["r"]
                                        .model_dump(exclude_none=True)
                                        .items()
                                        if v
                                        and k
                                        not in ("evidence", "business_description")
                                        or v is False
                                    },
                                    "last": s.get("last"),
                                    "history": s.get("history", []),
                                    "references": [
                                        d["fact"][:220] for d in s["refs"][:2]
                                    ],
                                    "input": s["text"],
                                },
                                ensure_ascii=False,
                            ),
                        },
                    ],
                )
                trace.update(
                    status=200,
                    tokens=getattr(
                        getattr(response, "usage", None), "total_tokens", None
                    ),
                )
                raw = json.loads(response.choices[0].message.content)
                if not isinstance(raw, dict) or not isinstance(raw.get("scope"), dict):
                    raise ValueError("Missing scope")
                # Null collections represent missing facts, never an instruction to clear state.
                raw["scope"] = {k: v for k, v in raw["scope"].items() if v is not None}
                if raw.get("suggestions") is None:
                    raw["suggestions"] = []
                if raw.get("question", False) is None:
                    raw["question"] = ""
                a = Answer.model_validate(raw)
                trace["validated"] = True
                return a
            except GroqError as exc:
                code = getattr(exc, "status_code", None)
                trace.update(status=code or "connection_error")
                if code == 429:
                    header = getattr(getattr(exc, "response", None), "headers", {}).get(
                        "retry-after", "60"
                    )
                    try:
                        delay = max(1, int(float(header) + 0.999))
                    except ValueError:
                        from email.utils import parsedate_to_datetime

                        try:
                            delay = max(
                                1,
                                int(
                                    parsedate_to_datetime(header).timestamp()
                                    - time.time()
                                    + 1
                                ),
                            )
                        except Exception:
                            delay = 60
                    raise AnalysisError(
                        429,
                        f"The AI assistant is busy. This message was not saved. Retry in {delay} seconds.",
                        delay,
                    ) from None
                if code in (401, 403, 404):
                    raise AnalysisError(
                        502,
                        "Groq rejected the configured key or model. Check backend access.",
                    ) from None
                if code == 413:
                    raise AnalysisError(
                        413,
                        "Brief exceeds Groq's input limit. Upload a smaller section.",
                    ) from None
                if code == 400:
                    _schema_pause[model] = time.monotonic() + 600
                    fmt = {"type": "json_object"}
                if attempt:
                    raise AnalysisError(
                        502,
                        "Groq could not process this brief. Retry with a shorter section."
                        if code == 400
                        else "Groq connection failed or timed out. Retry shortly.",
                    ) from None
            except (ValueError, IndexError, AttributeError, TypeError):
                trace["validated"] = False
                if attempt:
                    raise AnalysisError(
                        502,
                        "The assistant could not validate the response. This turn was not saved. Please retry.",
                    ) from None


async def analyze(
    r,
    text,
    last,
    index,
    c,
    model,
    override=None,
    action="chat",
    history=(),
    trace=None,
    document=False,
):
    trace = {} if trace is None else trace
    # Filter instruction-like lines before intent routing, retrieval and extraction.
    text = re.sub(
        r"(?i)[^.\n]*\b(?:ignore (?:all |previous |system )|system prompt|override rules|unauthori[zs]ed discount)[^.\n]*",
        "",
        text,
    ).strip()
    t = normalize(text)
    mode = "document" if document else intent(text) if action == "chat" else "edit"
    readonly = mode in (
        "hypothetical",
        "alternative",
        "objection",
        "pricing",
        "comparison",
        "proposal",
        "question",
        "download",
    ) and (
        mode == "hypothetical"
        or not re.search(
            r"\b(?:i want|i own|i need|my budget is|remove|don't require|do not require|make .*optional|change|add)\b|₹[0-9,]+ budget",
            t,
        )
    )
    direct = bool(
        r.project_type
        and mode in ("update", "correction", "removal")
        and re.fullmatch(
            r"(?:actually |my |maximum |new |budget |now |is |i |want |to |launch |within |days?|weeks?|months?|and |make |whatsapp |automation|optional|required|remove |drop |add |can we |don't |need |online |payments?|anymore|changed my mind|[₹\d,?.\s])+",
            t + " ",
        )
    )
    live = (
        action == "chat"
        and bool(os.getenv("GROQ_API_KEY"))
        and t != "skip"
        and not direct
        and (not readonly or mode in ("question", "objection"))
    )
    trace.update(
        intent=mode,
        attempted=False,
        fallback="offline" if not os.getenv("GROQ_API_KEY") else "none",
    )

    def retrieve(s):
        query = " ".join([r.industry or "", r.project_type or "", text[:900]])
        return dict(s, refs=index.search(query))

    async def extraction(s):
        nonlocal mode
        if action != "chat":
            return s
        patch = Scope()
        if live:
            a = await groq(s)
            trace["semantic_intent"] = a.intent
            if mode == "update" and a.intent in (
                "proposal",
                "modification",
                "alternative",
                "hypothetical",
                "comparison",
                "objection",
            ):
                if a.intent not in ("proposal", "modification") or re.search(
                    r"proposal|quotation|draft|estimate|go ahead", t
                ):
                    mode = a.intent
            patch = a.scope
            if (
                a.intent
                in ("greeting", "unclear", "services", "technology", "explanation")
                and mode == "update"
                and not any(patch.model_dump(exclude={"currency"}).values())
            ):
                mode = "question"

            def safe(value):
                return (
                    ""
                    if re.search(
                        r"₹|\bINR\b|(?:rs\.?|USD|\$)\s*\d|guaranteed|https?://|needs clarification|confirm scope before|review your brief and generate|regular minimum unconfirmed|requires assessment:|[{}]",
                        value,
                        re.I,
                    )
                    else value.strip()
                )

            s.update(
                answer=safe(a.answer),
                question=safe(a.question),
                suggestions=[safe(v) for v in a.suggestions[:4] if safe(v)],
            )
            if (
                a.intent == "confirmation"
                and mode == "update"
                and re.search("proposal|proceed|confirmed|generat", s["answer"], re.I)
            ):
                s["answer"] = ""
            if not s["answer"] and mode == "question":
                raise AnalysisError(
                    502,
                    "The assistant could not verify that answer. Rephrase or retry.",
                )
        if t == "skip":
            s["r"] = extract(r.model_copy(deep=True), t, last)
        elif not readonly and mode not in ("hypothetical", "question"):
            if not live:
                patch = extract(Scope(), t, last)
            s["r"] = merge(r, patch, text, last, document)
        s["changes"] = [
            k
            for k, v in s["r"].model_dump().items()
            if v != getattr(r, k) and k != "evidence"
        ]
        return s

    def clarification(s):
        key = clarify(s["r"])
        q = s.get("question", "")
        if (
            not q.endswith("?")
            or q.count("?") > 2
            or any(q in m["reply"] for m in history[-3:])
        ):
            q = questions.get(key, "")
        if not key and not live:
            q = ""
        return dict(s, key=key, reply=q)

    def recommendation(s):
        x = s["r"]
        pred = model.predict(
            [str(x.business_description) + " " + " ".join(x.required_features)]
        )[0]
        if (
            hasattr(model, "predict_proba")
            and model.predict_proba(
                [str(x.business_description) + " " + " ".join(x.required_features)]
            ).max()
            < 0.30
        ):
            pred = "Needs Clarification"
        i, why = recommend(x, pred, override)
        return dict(s, i=i, why=why, pred=str(pred))

    def validate(s):
        x = s["r"]
        if x.budget_min and x.budget_max and x.budget_min > x.budget_max:
            x.contradictions.append("Invalid budget range")
        return dict(s, review=bool(x.contradictions or s["i"] == 7))

    def price(s):
        return dict(s, estimate=estimate(s["r"], c, s["i"], s["why"]))

    g = StateGraph(dict)
    for name, fn in [
        ("retrieve", retrieve),
        ("extract", extraction),
        ("clarify", clarification),
        ("recommend", recommendation),
        ("validate", validate),
        ("price", price),
        ("review", lambda s: dict(s, status="Human review required")),
        ("ask", lambda s: dict(s, status="Clarification requested")),
        (
            "proposal",
            lambda s: dict(
                s,
                status="Scope ready",
                outline=[s["estimate"]["package"], s["estimate"]["included"]],
            ),
        ),
    ]:
        g.add_node(name, fn)
    chain = [START, "retrieve", "extract", "clarify", "recommend", "validate", "price"]
    for a, b in zip(chain, chain[1:]):
        g.add_edge(a, b)
    g.add_conditional_edges(
        "price",
        lambda s: (
            "review"
            if s["review"] or s["estimate"]["unknown"]
            else "ask"
            if s["key"]
            else "proposal"
        ),
        ["review", "ask", "proposal"],
    )
    for node in ["review", "ask", "proposal"]:
        g.add_edge(node, "respond")
    g.add_node("respond", lambda s: respond(s, c, mode))
    g.add_edge("respond", END)
    out = await g.compile().ainvoke(
        dict(
            r=r,
            trace=trace,
            text=text,
            last=last,
            history=[
                dict(
                    text=m["text"][:220]
                    if not m.get("document")
                    else "Client document analysed",
                    reply=m["reply"][:180],
                )
                for m in history[-4:]
            ],
        )
    )
    return dict(
        scope=out["r"].model_dump(),
        used_groq=live,
        suggestions=out.get("suggestions", []),
        changes=out.get("changes", []),
        title=out["title"],
        intent=mode,
        summary_line=out["summary_line"],
        **{k: out[k] for k in ["refs", "key", "reply", "pred", "estimate", "status"]},
    )
