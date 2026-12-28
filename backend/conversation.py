"""Turn intent, explicit corrections and customer-facing decisions."""

import re


def intent(text):
    t = text.lower().strip().replace("’", "'")
    if re.search(r"\b(?:generate|prepare|create|proceed|draft|make|send)\b.{0,80}\bproposal\b", t):
        return "proposal"
    if re.search(r"what if|suppose|hypothetic|if i (?:increase|spend|raise|change)", t):
        return "hypothetical"
    if re.search(r"download.*(?:proposal|pdf)", t):
        return "download"
    if re.search(r"edit|revise|modify", t) and "proposal" in t:
        return "modification"
    if re.search(r"create.*quotation|final estimate|confirm.*requirements", t):
        return "proposal"
    if re.search(r"why.*expensive|too expensive|postpone|over my budget", t):
        return "objection"
    if re.search(
        r"(?:compare|difference|versus| vs ).*(?:package|launch|business|commerce)", t
    ):
        return "comparison"
    if re.search(r"remove|drop |don't (?:need|want|require)|do not (?:need|want|require)|no longer", t):
        return "removal"
    if re.search(r"actually|changed my mind|instead|make .*optional", t):
        return "correction"
    if re.search(
        r"(?:can|could) (?:we|you) (?:add|include|build)|i (?:own|sell|run|have|want|need|can spend)|my (?:business|budget|maximum)",
        t,
    ) and not re.search(r"generate|proposal|cheaper|alternative", t):
        return "update"
    if re.search(
        r"explain|what is|how does|why does|do i really|difference between", t
    ):
        return "question"
    if re.search(
        r"\b(?:generate|prepare|create|proceed|draft|make|send)\b.{0,65}\bproposal\b|\b(?:i confirm|confirmed)\b.{0,25}(?:requirements|scope|brief)|^proceed\b",
        t,
        re.S,
    ) and not re.search("don't|do not|not yet", t):
        return "proposal"
    if re.search(
        r"cheaper|alternativ|affordable|reduce (?:the )?cost|save money|lower.cost|within my budget",
        t,
    ):
        return "alternative"
    if re.search(
        r"how much|\bwhat\b.*(?:price|cost|budget)|pricing|breakdown|shortfall|cost estimate|payment milestones|discount",
        t,
    ):
        return "pricing"
    return "question" if t.endswith("?") else "update"


def corrections(r, text, last=""):
    t = " ".join(text.lower().split())
    # Only explicit amounts, not the number of products or a proposed package price.
    amounts = list(
        re.finditer(
            r"(?:₹|rs\.?|inr)\s*([\d,]+(?:\.\d+)?)\s*(k\b|lakhs?)?|\b(\d+(?:\.\d+)?)\s*(k\b|lakhs?)|(?:budget|spend|afford|maximum|cap)\D{0,15}([\d,]{3,})",
            t,
        )
    )
    if amounts and (
        not t.endswith("?")
        or re.search(r"my .*budget|budget is|change|update|set my", t)
    ):

        def value(m):
            unit = m[2] or m[4]
            return int(
                float((m[1] or m[3] or m[5]).replace(",", ""))
                * (1000 if unit == "k" else 100000 if unit else 1)
            )

        r.budget_max = value(amounts[-1])
        r.budget_min = None
        if (
            len(amounts) > 1
            and re.search(
                r"between|–|-|\bto\b", t[amounts[-2].end() : amounts[-1].start()]
            )
            and not re.search(r"change|instead|now|from", t)
        ):
            r.budget_min = value(amounts[-2])
        r.contradictions = [v for v in r.contradictions if "budget" not in v.lower()]
    elif last == "budget_max" and t.isdigit():
        r.budget_max = int(t)
        r.budget_min = None
    m = re.search(r"\b(\d+)[ -]+(days?|weeks?|months?)\b", t)
    if m:
        r.deadline = f"{m[1]} {m[2]}"
    for field, pattern in [
        ("product_count", r"(\d+)\s*(?:products?|skus?|items?)\b"),
        ("required_pages", r"(\d+)[ -]*pages?\b"),
    ]:
        matches = re.findall(pattern, t)
        if matches:
            setattr(r, field, int(matches[-1]))
    if re.search(r"motorcycle accessor", t):
        r.industry = "Motorcycle Accessories"
    if re.search(
        r"e-?commerce|shopping cart|checkout|sell online", t
    ) and not re.search(
        "no checkout|without checkout|no online ordering|no shopping cart", t
    ):
        r.shopping_cart = True
    if r.shopping_cart:
        r.project_type = "E-commerce Website"
    if re.search(r"(?:no|without|don't|do not|not require|postpone|later).*?(?:online )?(?:membership )?payments?", t):
        r.payment_gateway = False
        r.required_features = [x for x in r.required_features if not re.search(r"payment|gateway|upi|card", x, re.I)]
        r.excluded_features = list(dict.fromkeys(r.excluded_features + ["Online payments"]))
    elif re.search(r"upi|card payments?", t) and not re.search(r"not sure|whether|should i|considering", t):
        r.payment_gateway = True
    if r.payment_gateway:
        for method, pattern in [("UPI", r"\bupi\b"), ("Card payments", r"\bcards?\b")]:
            if re.search(pattern, t) and not any(
                re.search(pattern, x, re.I) for x in r.required_features
            ):
                r.required_features.append(method)
    if "launch website" in t and "select" in t:
        r.selected_package = "Launch Website"
    if not t.endswith("?"):
        for clause in re.split(r"[.;,\n]", t):
            for pattern, label, field in [
                (
                    r"whatsapp.*(?:automat|notification)|automat.*whatsapp",
                    "WhatsApp automation",
                    "whatsapp_automation",
                ),
                (r"\bcms\b", "CMS", "cms_required"),
                (r"login|authentication", "Authentication", "authentication"),
                (r"analytics", "Analytics", None),
            ]:
                if not re.search(pattern, clause):
                    continue
                group = (
                    "optional_features"
                    if "optional" in clause
                    else "excluded_features"
                    if re.search(
                        r"\b(no|remove|without|excluded?|drop)\b|don.t need", clause
                    )
                    else "future_features"
                    if re.search("later|next year|future", clause)
                    else "required_features"
                )
                for key in (
                    "required_features",
                    "optional_features",
                    "excluded_features",
                    "future_features",
                ):
                    setattr(
                        r,
                        key,
                        [x for x in getattr(r, key) if not re.search(pattern, x, re.I)],
                    )
                getattr(r, group).append(label)
                if field:
                    setattr(r, field, group == "required_features")
                if field == "whatsapp_automation":
                    r.whatsapp_integration = group == "required_features" or any(
                        "contact button" in x.lower() for x in r.required_features
                    )
                r.contradictions = [
                    v for v in r.contradictions if not re.search(pattern, v, re.I)
                ]
    r.contradictions = [
        v
        for v in r.contradictions
        if not re.search(
            r"package|launch website|exceeds.*limit|over budget|budget.*(?:insufficient|below|exceed)",
            v,
            re.I,
        )
    ]
    return r


def title(r, e):
    name = r.business_name or r.industry or ""
    if r.industry and (
        not r.business_name or re.search(r"\b(store|shop|website)$", name, re.I)
    ):
        name = r.industry
    if not name and not r.project_type and r.payment_gateway:
        return "Online Payment Integration"
    if r.project_type == "SaaS":
        return "Subscription SaaS Platform"
    if r.project_type == "Marketplace":
        return "Online Marketplace"
    if r.business_category == "Dental Clinic":
        return "Dental Clinic Website"
    if r.business_category == "Gym":
        return f"Gym Website - {r.location}" if r.location else "Gym Website"
    if r.business_category == "Motorcycle Accessories":
        name = "Motorcycle Accessories"
    if r.business_category == "Restaurant":
        return (
            "Restaurant Ordering Website" if r.shopping_cart else "Restaurant Website"
        )
    if r.business_category == "Education" and r.authentication:
        return "Student Management Portal"
    if r.business_category == "Real Estate":
        return "Real Estate Property Platform"
    kind = (
        "E-commerce Store"
        if r.shopping_cart
        else "Platform"
        if r.project_type in ("SaaS", "Marketplace")
        else "Website"
        if r.project_type == "Website"
        else "Project"
    )
    return (
        f"{name.title()[:40]} {kind}".strip()
        if name
        else (r.project_type or "New discovery")
    )


def relevant(r):
    keys = ["project_type", "budget_max", "deadline"]
    if r.shopping_cart or re.search(
        "commerce|online store", r.project_type or "", re.I
    ):
        keys += ["product_count", "payment_gateway"]
    elif re.search("website|portfolio|catalogue", r.project_type or "", re.I):
        if (
            r.industry in ["shop", "store", "clothing shop"]
            or "catalogue" in r.required_features
        ):
            keys.append("shopping_cart")
        keys.append("required_pages")
    elif r.project_type == "Maintenance":
        keys.append("care")
    if r.project_type == "Marketplace" and not r.required_features:
        keys.append("required_features")
    if r.business_category == "Dental Clinic":
        keys.insert(3, "booking_mode")
    if not r.business_description or r.industry:
        keys.append("industry")
    if r.objective:
        keys.append("objective")
    if r.whatsapp_integration:
        keys.append("whatsapp_automation")
    return keys[:1] + keys[3:] + keys[1:3]


def describe(r, e, c):
    keys = relevant(r)
    count = sum(getattr(r, k) not in (None, "Unclear", "", []) for k in keys)
    score = round(100 * count / (len(keys) + len(r.contradictions)))
    delta = e["difference"]
    budget = "Over budget" if delta is not None and delta < 0 else e["budget"]
    fit = (
        "Conflicting requirements"
        if r.contradictions
        else "Assessment needed"
        if e["unknown"]
        else "Selected plan incompatible"
        if r.selected_package and r.selected_package != e["package"]
        else "Compatible"
    )
    ready = (
        "Resolve contradictions"
        if r.contradictions
        else "More details needed"
        if r.missing_information
        else "Preliminary only"
        if fit != "Compatible" or budget != "Within known scope"
        else "Ready for review"
    )
    e.update(completeness=score, compatibility=fit, budget=budget, readiness=ready)

    def money(v):
        return f"₹{v:,}" if v is not None else "unconfirmed"

    basic = c["packages"][0]
    if r.project_type == "Marketplace":
        e["alternative"] = (
            f"A marketplace needs separate seller, ordering and fulfilment workflows. To test demand, a {basic['name']} enquiry site is {money(basic['regular'])} regular"
            + (
                f" or {money(basic['offer'])} with a confirmed promotional slot"
                if e["conditional"]
                else ""
            )
            + ". It would have no checkout, seller dashboard or order tracking."
        )
    elif r.shopping_cart:
        e["alternative"] = (
            f"Start with {basic['name']} at {money(basic['regular'])} regular for up to {basic['pages']} pages. Feature a few products and take WhatsApp enquiries. Defer the cart, payments and order management. If checkout is essential, launching with {c['packages'][3]['products']} products avoids excess setup but keeps the store price."
        )
    elif e["regular"] and e["regular"] > basic["regular"]:
        e["alternative"] = (
            f"The smaller {basic['name']} package costs {money(basic['regular'])} regular. Combine content into {basic['pages']} pages and start with a contact form. Defer extra pages, integrations and custom workflows until a later phase."
        )
    else:
        e["alternative"] = (
            "Start with a single enquiry page and request a separate quote before expanding."
        )
    if e["regular"] is None:
        return "I need a clearer picture of the main workflow before I can price it."
    parts = [f"The {e['package']} starts at {money(e['regular'])} at regular rates."]
    if delta is not None and delta < 0:
        parts.append(f"That is {money(-delta)} above your budget.")
    if e["conditional"]:
        gap = e["promotional_gap"]
        parts.append(
            f"If a promotional slot is confirmed by {e['expiry']}, the minimum is {money(e['conditional'])}"
            + (f", still {money(gap)} over budget" if gap else "")
            + "."
        )
    if e["unknown"]:
        parts.append("We still need to price " + ", ".join(e["unknown"]) + ".")
    if e["package"] == "E-commerce Website":
        parts.append("Payment gateway integration is included.")
    return " ".join(parts)


def respond(s, c, mode):
    r, e = s["r"], s["estimate"]
    cost = describe(r, e, c)
    details = [title(r, e)]
    if r.product_count is not None:
        details.append(f"{r.product_count} products")
    if r.budget_max is not None:
        details.append(f"₹{r.budget_max:,} budget")
    if r.deadline:
        details.append(r.deadline)
    if r.optional_features:
        details.append("Optional: " + ", ".join(r.optional_features))
    summary = " · ".join(details)
    answer = s.get("answer", "").strip()
    question = s.get("reply", "")
    if mode == "hypothetical":
        trial = r.model_copy(deep=True)
        corrections(trial, s["text"].rstrip("?"))
        n = trial.budget_max
        if n and e["regular"]:
            delta = n - e["regular"]
            reply = f"At ₹{n:,}, you would be ₹{abs(delta):,} {'above' if delta >= 0 else 'below'} the regular minimum before unpriced work. I’ve kept your current budget unchanged."
        else:
            reply = (
                answer
                or "That would be a separate option. Which part of the scope would you change?"
            )
    elif mode in ("proposal", "download", "modification"):
        reply = "I’ve gathered your current requirements below. You can refine them or download a preliminary proposal for review."
    elif mode in ("alternative", "objection"):
        if (
            r.shopping_cart
            and r.product_count
            and r.product_count > c["packages"][3]["products"]
        ):
            limit = c["packages"][3]["products"]
            first = f"Keep checkout and launch with your {limit} best sellers. Move the other {r.product_count - limit} products to phase two. That avoids an unpriced setup task, but the store itself still starts at ₹{e['regular']:,} regular."
            if e["optional_items"]:
                first += (
                    " "
                    + " and ".join(x["label"] for x in e["optional_items"])
                    + " is already outside that minimum."
                )
            second = e["alternative"].split(" If checkout")[0]
            reply = (
                (answer + "\n\n" if answer else "")
                + "**Keep online sales**\n\n"
                + first
                + "\n\n**Start with enquiries**\n\n"
                + second
                + "\n\nWhich matters more for launch, online payment or the lower initial cost?"
            )
        else:
            reply = (answer + "\n\n" if answer else "") + e["alternative"]
            if (
                r.budget_max
                and c["packages"][0]["regular"] <= r.budget_max
                and e["regular_gap"]
            ):
                reply += f" That would leave ₹{r.budget_max - c['packages'][0]['regular']:,} of your budget before any extras."
            if r.booking_mode == "Manual enquiries":
                reply += " Keep appointment requests manual and group treatments on one page. Would you prefer that or the original layout?"
            elif not e["regular_gap"]:
                reply += "\n\n" + cost
    elif mode == "pricing":
        reply = cost + " " + e["terms"]
    elif mode == "comparison":
        reply = "\n\n".join(
            f"**{p['name']}** · ₹{p['regular']:,} regular. {p['includes']}."
            for p in c["packages"]
            if p["name"].lower().split()[0] in s["text"].lower()
            or not re.search("launch|business|custom|commerce", s["text"], re.I)
        )
    elif mode == "question":
        reply = answer or (
            "Included: " + e["included"]
            if e["regular"]
            else "Which service or project goal would you like to explore?"
        )
    else:
        changes = s.get("changes", [])
        if not answer:
            facts = []
            if "budget_max" in changes and r.budget_max is not None:
                facts.append(f"your budget of ₹{r.budget_max:,}")
            if "deadline" in changes and r.deadline:
                facts.append(f"a requested timeline of {r.deadline}")
            if "optional_features" in changes and r.optional_features:
                facts.append("optional " + ", ".join(r.optional_features))
            if "excluded_features" in changes and r.excluded_features:
                facts.append("the removal of " + ", ".join(r.excluded_features))
            answer = (
                "I’ve noted " + " and ".join(facts) + "."
                if facts
                else "I’ve updated the brief for " + title(r, e) + "."
            )
        reply = answer
        if not answer.strip():
            reply = "What would you like your customers to do?"
        if r.project_type == "Marketplace" and not e["regular"]:
            store = c["packages"][3]
            reply = f"A single-seller store starts at ₹{store['regular']:,} regular. An independent seller marketplace needs a separate technical assessment."
            if r.budget_max is not None and r.budget_max < store["regular"]:
                reply += (
                    f" Your ₹{r.budget_max:,} budget falls short of the regular store price. "
                    + e["alternative"]
                )
            reply += "\n\nWill you sell your own stock or host other sellers?"
        elif (
            mode == "document"
            and r.product_count
            and r.shopping_cart
            and r.product_count > c["packages"][3]["products"]
        ):
            limit = c["packages"][3]["products"]
            reply = (
                f"I found a store brief for {r.product_count} products"
                + (" with online payments" if r.payment_gateway else "")
                + f". Initial setup covers {limit} products. Would you like to launch with all {r.product_count} or add the rest in a second phase?"
            )
        elif e["regular_gap"] and (
            "budget_max" in changes
            or "optional_features" in changes
            or "required_features" in changes
        ):
            reply += (
                "\n\n"
                + cost
                + "\n\n"
                + e["alternative"]
                + " Would you like to explore a phased launch?"
            )
        elif question and not answer.endswith("?"):
            reply += "\n\n" + question
    return dict(s, reply=reply, summary_line=summary, intent=mode, title=title(r, e))
