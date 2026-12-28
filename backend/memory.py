"""Merge evidence from a single turn. Commercial and hypothetical statements are not edits."""

import re
from conversation import corrections

UNITS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
NUMBERS = {x: i for i, x in enumerate(UNITS)}
NUMBERS.update(
    {
        x: i * 10
        for i, x in enumerate(
            "twenty thirty forty fifty sixty seventy eighty ninety".split(), 2
        )
    }
)


def normalize(text):
    return re.sub(
        r"\b("
        + "|".join(NUMBERS)
        + r")(?:[- ]("
        + "|".join(UNITS[1:10])
        + r"))?(?= (?:pages?|products?|items?|days?|weeks?|months?|lakhs?)\b)",
        lambda m: str(NUMBERS[m[1]] + NUMBERS.get(m[2], 0)),
        text.lower().replace("’", "'"),
    )


DOMAINS = [
    ("dental|dentist", "Healthcare / Dental Services", "Dental Clinic"),
    ("(?:motorcycle|bike) accessor", "Automotive Retail", "Motorcycle Accessories"),
    ("restaurant|cafe|bistro", "Food and Hospitality", "Restaurant"),
    ("real estate|property agency", "Real Estate", "Real Estate"),
    ("school|college|educational institute", "Education", "Education"),
    ("saas", "Software", "SaaS"),
]


def merge(old, patch, text, last, document=False):
    t = normalize(text)
    has = lambda pat: bool(re.search(pat, t))
    r = old.model_copy(deep=True)
    signals = {
        "seo_level": r"\bseo\b|search engine",
        "care": "care|maintenance",
        "maintenance_required": "care|maintenance|maintain|support",
        "required_pages": r"\bpages?\b",
        "product_count": r"\bproducts?\b|items|skus",
        "booking_mode": "appointment|book|slot|confirm|manual",
        "selected_package": "select|choose|prefer|package|plan",
        "business_name": "called|name|known as|brand",
    }
    for field in [
        "industry",
        "business_category",
        "business_name",
        "location",
        "objective",
        "target_customers",
        "existing_website",
        "project_type",
        "business_description",
        "deadline",
        "product_count",
        "required_pages",
        "budget_max",
        "budget_min",
        "care",
        "maintenance_required",
        "booking_mode",
        "seo_level",
        "selected_package",
    ]:
        v = getattr(patch, field)
        if field in signals and field != last and not has(signals[field]):
            continue
        if field == "business_description" and old.business_description:
            continue
        if v is None:
            continue
        if (
            field
            in (
                "business_description",
                "business_name",
                "business_category",
                "industry",
                "location",
                "objective",
                "project_type",
            )
            and getattr(r, field)
            and not has("actually|instead|change|switch|rather")
        ):
            continue
        if field.startswith("budget") and not (
            last == "budget_max" or has("budget|afford|spend|₹|inr|lakh|[0-9]k")
        ):
            continue
        if field == "deadline" and not (
            last == "deadline"
            or has(r"\d+ (days|months|weeks)|by |deadline|asap|tomorrow")
        ):
            continue
        setattr(r, field, v)
    for field, pattern in {
        "authentication": "login|account|sign in|authenticat|register|portal",
        "admin_dashboard": "admin|dashboard",
        "cms_required": r"\bcms\b|wordpress|manage content|blog",
        "shopping_cart": "checkout|sell|order|purchase|basket|cart|commerce|buy|browse",
        "payment_gateway": "payment|pay |upi|card|cash",
        "whatsapp_automation": "whatsapp|automation|automated",
        "whatsapp_integration": "whatsapp",
    }.items():
        if getattr(patch, field) != None and (has(pattern) or field == last):
            setattr(r, field, getattr(patch, field))
    for group in (
        "required_features",
        "optional_features",
        "excluded_features",
        "future_features",
        "integrations",
    ):
        for item in getattr(patch, group):
            words = set(re.findall(r"[a-z]{3,}", item.lower())) - set(
                "online user basic website integration system and for site with business service management services".split()
            )
            if not any(w in t for w in words):
                continue
            if group == "optional_features" and not has(
                "optional|nice to have|if possible"
            ):
                continue
            if group == "future_features" and not has("later|future|next year|might"):
                continue
            if group == "excluded_features" and not has(
                "no |not |without|remove|drop|don't"
            ):
                continue
            if group != "integrations":
                for other in (
                    "required_features",
                    "optional_features",
                    "excluded_features",
                    "future_features",
                ):
                    setattr(
                        r,
                        other,
                        [
                            x
                            for x in getattr(r, other)
                            if x.casefold() != item.casefold()
                        ],
                    )
            if item not in getattr(r, group):
                getattr(r, group).append(item)
    for pat, industry, category in DOMAINS:
        if has(pat):
            r.industry = industry
            r.business_category = category
            break
    if m := re.search(r"\bin ([a-z]+(?: [a-z]+)?)(?= and |[,.?]|$)", t):
        if not m[1].startswith("the "):
            r.location = m[1].title()
    if has(r"website|web site|portfolio|catalogue|pages?\b") and not (
        r.project_type in ("Marketplace", "SaaS") and not has("instead|switch")
    ):
        r.project_type = "Website"
    if has("saas|subscription.based platform"):
        r.project_type = "SaaS"
    if has("amazon|swiggy|marketplace"):
        r.project_type = "Marketplace"
        r.objective = "Define a marketplace launch"
    if has(
        "sell .*online|sell online|buy online|purchase directly|online shop|online store"
    ):
        r.shopping_cart = True
    if has(
        "request appointment|appointment (?:request|enquir)|confirm .*manually|manual confirmation"
    ):
        r.booking_mode = "Manual enquiries"
        r.project_type = "Website"
        if "Appointment requests" not in r.required_features:
            r.required_features.append("Appointment requests")
    elif has("real.time booking|live availability|choose available|instant booking"):
        r.booking_mode = "Real-time booking"
    if has("maps") and not any("maps" in x.lower() for x in r.integrations):
        r.integrations.append("Google Maps")
    if has("basic seo"):
        r.seo_level = "Basic"
    if has("digital menu") and not any(
        "menu" in x.lower() for x in r.required_features
    ):
        r.required_features.append("Digital menu")
    if has("whatsapp (?:contact|enquir|button)|contact button"):
        r.whatsapp_integration = True
        r.whatsapp_automation = False
    if not r.objective and r.project_type:
        r.objective = (
            "Sell products online"
            if r.shopping_cart
            else "Present services online"
            if r.project_type == "Website"
            else r.project_type
        )
    if not r.business_description:
        r.business_description = text[:220]
    if patch.contradictions:
        r.contradictions = list(dict.fromkeys(r.contradictions + patch.contradictions))
    corrections(r, t.rstrip("?"), last)
    if r.business_category == "Motorcycle Accessories":
        r.industry = "Automotive Retail"
    if r.shopping_cart:
        r.project_type = "E-commerce Website"
    if has(
        r"(?:no |without |don't (?:need|want) |remove |drop )(?:online )?(?:ordering|orders|checkout|shopping cart)|browse only|catalogue only|only want a catalogue"
    ):
        r.shopping_cart = False
        r.project_type = "Website"
        r.required_features = [
            x
            for x in r.required_features
            if not re.search("checkout|shopping cart|online order", x, re.I)
        ]
    payment_clause = next(
        (
            part
            for part in reversed(re.split(r"[.;\n]|\bbut\b", t))
            if re.search(r"\b(?:payments?|pay online|upi|cards?)\b", part)
        ),
        "",
    )
    if re.search(
        r"(?:no |without |don't (?:want|need|require)|do not (?:want|need|require)|remove |drop |not required|anymore|optional|postpone|later)",
        payment_clause,
    ):
        r.payment_gateway = False
        for group in [
            "required_features",
            "integrations",
            "optional_features",
            "excluded_features",
        ]:
            setattr(
                r,
                group,
                [
                    x
                    for x in getattr(r, group)
                    if not re.search("payment|gateway|upi|card", x, re.I)
                ],
            )
        (
            r.optional_features if "optional" in payment_clause else r.excluded_features
        ).append("Online payments")
        r.contradictions = [
            x for x in r.contradictions if not re.search("payment|upi", x, re.I)
        ]
    elif payment_clause and not re.search(
        "later|next year|might|future", payment_clause
    ):
        r.payment_gateway = True
        r.excluded_features = [
            x for x in r.excluded_features if "payment" not in x.lower()
        ]
        if not has("don't|without|no "):
            r.contradictions = [
                x for x in r.contradictions if not re.search("payment|upi", x, re.I)
            ]
    if r.whatsapp_automation is False:
        r.integrations = [x for x in r.integrations if "whatsapp" not in x.lower()]
    if has(r"(?:no|without|don't|do not|not require|not have|postpone|later).*cms|cms.*(?:not required|optional|later)"):
        r.cms_required = False
        r.required_features = [x for x in r.required_features if x.casefold() != "cms"]
        r.excluded_features = list(dict.fromkeys(r.excluded_features + ["CMS"]))
    if has("cms") and r.cms_required is False:
        r.integrations = [x for x in r.integrations if "cms" not in x.lower()]
    if r.project_type == "Marketplace":
        r.shopping_cart = None
    if document:
        for label, field in [
            ("products", "product_count"),
            ("pages", "required_pages"),
        ]:
            if m := re.search(r"\b" + label + r"\s+(\d+)\b", t):
                setattr(r, field, int(m[1]))
        for k, v in old.model_dump().items():
            if v not in (None, "", []) and k not in ("evidence", "missing_information"):
                setattr(r, k, v)
    r.evidence = (old.evidence + [text[:300]])[-12:]
    return type(old).model_validate(r.model_dump())
