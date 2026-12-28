from datetime import datetime, date
from zoneinfo import ZoneInfo
from pydantic import BaseModel, NonNegativeInt, ConfigDict
from typing import Literal


class Scope(BaseModel):
    model_config = ConfigDict(extra="forbid", str_max_length=2000)
    business_name: str | None = None
    business_category: str | None = None
    location: str | None = None
    objective: str | None = None
    target_customers: str | None = None
    existing_website: str | None = None
    booking_mode: str | None = None
    industry: str | None = None
    business_description: str | None = None
    project_type: str | None = None
    selected_package: str | None = None
    required_pages: NonNegativeInt | None = None
    product_count: NonNegativeInt | None = None
    required_features: list[str] = []
    optional_features: list[str] = []
    excluded_features: list[str] = []
    future_features: list[str] = []
    shopping_cart: bool | None = None
    payment_gateway: bool | None = None
    authentication: bool | None = None
    admin_dashboard: bool | None = None
    whatsapp_integration: bool | None = None
    whatsapp_automation: bool | None = None
    cms_required: bool | None = None
    seo_level: str | None = None
    integrations: list[str] = []
    budget_min: NonNegativeInt | None = None
    budget_max: NonNegativeInt | None = None
    currency: Literal["INR"] = "INR"
    deadline: str | None = None
    maintenance_required: bool | None = None
    care: Literal["Basic", "Growth", "Priority"] | None = None
    missing_information: list[str] = []
    contradictions: list[str] = []
    evidence: list[str] = []
    skipped: list[str] = []


def recommend(r, hint="", override=None):
    f = " ".join(r.required_features).lower()
    commerce = (
        r.shopping_cart
        or "e-commerce" in (r.project_type or "").lower()
        or any(word in f for word in ("shopping cart", "checkout"))
    )
    custom = any(
        word in f
        for word in (
            "multi-vendor",
            "marketplace",
            "custom workflow",
            "custom portal",
            "attendance",
            "subscription management",
            "bespoke",
        )
    )
    if r.project_type == "Marketplace" and not (
        commerce or custom or r.authentication or r.admin_dashboard
    ):
        i, why = (
            7,
            "Confirm who sells and fulfils orders before selecting a store or a custom marketplace.",
        )
    elif (
        r.booking_mode == "Real-time booking"
        or r.project_type in ("Marketplace", "SaaS", "Custom Web Application")
        and not commerce
    ):
        i, why = (
            4,
            "A shared application needs persistent data, account controls or live availability.",
        )
    elif custom:
        i, why = 4, "Bespoke workflow or platform requirements"
    elif commerce:
        i, why = (
            3,
            "Storefront with standard checkout, online payments and order management",
        )
    elif (
        r.authentication
        or r.admin_dashboard
        and r.project_type == "Application"
        and not r.shopping_cart
        or any(
            x in f
            for x in ["database", "subscription", "attendance", "workflow", "portal"]
        )
    ):
        i, why = 4, "Account access or bespoke business logic"
    elif r.shopping_cart:
        i, why = 3, "Online checkout and order processing"
    elif "redesign" in f:
        i, why = 5, "Changes to an existing site"
    elif r.project_type == "Maintenance":
        i, why = 6, "Ongoing care only"
    elif r.project_type in ["AI Automation", "Unclear", None] or r.contradictions:
        i, why = 7, "The service depends on what visitors need to do."
    elif (
        (r.required_pages or 0) > 7
        or r.seo_level == "Advanced"
        or "animation" in f
        or "advanced API" in r.integrations
    ):
        i, why = 2, "Page volume or advanced content and integrations"
    elif (
        (r.required_pages or 0) > 3
        or r.cms_required
        or r.integrations
        or "analytics" in f
        or (not r.required_pages and hint == "Business Website")
    ):
        i, why = 1, "Business features or page count"
    else:
        i, why = 0, "Small informational site, subject to page confirmation"
    return (override, "Reviewer selection") if override is not None else (i, why)


def estimate(r, c, i, why, today=None):
    p = c["packages"][i] if i < 5 else None
    name = (
        p["name"]
        if p
        else ["Website redesign", "Website Maintenance", "Needs Clarification"][i - 5]
    )
    risks = list(r.contradictions)
    unknown = []
    items = []
    if r.selected_package and r.selected_package != name:
        risks.append("Requested " + r.selected_package + " differs from " + name)
    if r.project_type == "Marketplace":
        unknown.append("Seller model, payments and fulfilment")
    if r.shopping_cart and i != 3:
        unknown.append("Commerce workflow")
    if "inventory" in r.required_features:
        unknown.append("Inventory system")
    if r.admin_dashboard and i not in (3, 4):
        unknown.append("Dashboard")
    if r.seo_level == "Advanced" and i != 2:
        unknown.append("Advanced SEO")
    if r.authentication and i not in (3, 4):
        unknown.append("User accounts")
    if i == 3 and (r.product_count or 0) > p["products"]:
        unknown.append(f"{r.product_count - p['products']} extra products")

    def add(key, n=1):
        a, b = c["addons"][key]
        if a is None:
            unknown.append(key)
        else:
            items.append(
                dict(label=key, quantity=n, minimum=a * n, maximum=b * n if b else None)
            )

    if p and p["pages"] and (r.required_pages or 0) > p["pages"]:
        add("page", r.required_pages - p["pages"])
    if i == 5:
        add("redesign")
    if i == 7:
        unknown.append("Solution design")
    if r.cms_required and i != 2:
        add("CMS")
    if r.payment_gateway and i != 3:
        add("gateway")
    if r.whatsapp_automation:
        add("automation")
    if r.whatsapp_integration and i > 2 and not r.whatsapp_automation:
        unknown.append("WhatsApp contact")
    if "migration" in str(r.required_features).lower():
        add("migration")
    if (
        r.integrations
        and i not in (1, 2, 4)
        and any(
            not any(
                w in v.lower()
                for w in ("upi", "card", "payment", "gateway", "whatsapp")
            )
            for v in r.integrations
        )
    ):
        add("API")
    if r.maintenance_required and not r.care:
        unknown.append("Care tier")
    if r.missing_information:
        risks.append("Incomplete brief")
    if p and p["starting"]:
        risks.append("Starting price only")
    base = p["regular"] if p else None
    extra = sum(x["minimum"] for x in items)
    low = base + extra if p else extra if i == 5 else None
    high = (
        base + sum(x["maximum"] for x in items)
        if p and not p["starting"] and not unknown and all(x["maximum"] for x in items)
        else None
    )
    valid = (
        today or datetime.now(ZoneInfo("Asia/Kolkata")).date()
    ) <= date.fromisoformat(c["expiry"]) and c["availability"] != "Exhausted"
    promo = p["offer"] + extra if p and valid else None
    delta = r.budget_max - low if low and r.budget_max is not None else None
    if delta is not None and delta < 0:
        risks.append("Above regular budget")
    return dict(
        package=name,
        regular_gap=max(0, -delta) if delta is not None else None,
        promotional_gap=max(0, promo - r.budget_max)
        if promo and r.budget_max is not None
        else None,
        optional_items=[
            dict(label=label, minimum=c["addons"][key][0], maximum=c["addons"][key][1])
            for term, label, key in [
                ("whatsapp automation", "WhatsApp automation", "automation"),
                ("cms", "CMS", "CMS"),
                ("payment", "Payment integration", "gateway"),
                ("migration", "Migration", "migration"),
            ]
            if term in " ".join(r.optional_features).lower()
            and key not in [x["label"] for x in items]
            and not (i == 3 and key == "gateway" or i == 2 and key == "CMS")
        ],
        reason=why,
        alternative=[
            "Business Website",
            "Business Pro",
            "Custom Web Application",
            "Custom Web Application",
            "Phase scope",
            "Rebuild",
            "One-off audit",
            "Discovery call",
        ][i],
        included=p["includes"] if p else why,
        unknown=unknown,
        risks=risks,
        items=items,
        base=base,
        regular=low,
        maximum=high,
        conditional=promo,
        offer_base=p["offer"] if promo else None,
        monthly=c["monthly"].get(r.care),
        difference=delta,
        budget="Unconfirmed"
        if delta is None or high is None
        else "Within known scope"
        if r.budget_max >= high
        else "Review budget",
        milestones_paise=[low * k for k in (50, 30, 20)] if low else [],
        terms=c["terms"],
        expiry=c["expiry"],
        source=c["source"],
        version=c["version"],
    )
