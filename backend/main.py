from fastapi import Query
from fastapi.exceptions import RequestValidationError
import time, asyncio, secrets, jwt, joblib, json, sqlite3, csv
from io import StringIO
from pathlib import Path
from datetime import date, datetime
from zoneinfo import ZoneInfo
from contextlib import asynccontextmanager
from collections import defaultdict, deque
from fastapi import FastAPI, HTTPException, Depends, UploadFile, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr, Field
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from pymongo.errors import DuplicateKeyError
from db import Store, env
from pricing import Scope
from rag import Index, read
from documents import client_text
from conversation import corrections
from flow import analyze, AnalysisError
from documents import render, parse, sections, costs
from train import train

uid = lambda: secrets.token_hex(12)
ph = PasswordHasher()
stages = [
    "New",
    "Discovery in progress",
    "Requirements collected",
    "Proposal generated",
    "Under review",
    "Approved",
    "Rejected",
    "Converted",
    "Closed",
]


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class Turn(BaseModel):
    request_id: str | None = Field(None, pattern=r"^[a-zA-Z0-9-]{8,64}$")
    revision: int | None = None
    text: str = Field(min_length=1, max_length=24000)


class Edit(BaseModel):
    revision: int | None = None
    scope: Scope
    override: int | None = Field(None, ge=0, le=4)
    summary: str = Field("", max_length=1200)


class Change(BaseModel):
    index: int = Field(ge=0, le=4)
    regular: int = Field(gt=0, le=100000000)
    offer: int = Field(gt=0)
    includes: str = Field(min_length=5, max_length=800)
    availability: str = Field(pattern="^(Unconfirmed|Exhausted)$")


def refresh_offer(s):
    e = s.get("estimate")
    if e and datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat() > e["expiry"]:
        e.update(conditional=None, offer_base=None, promotional_gap=None)
    return s


def create(store=None):
    secret = env("JWT_SECRET_KEY") or secrets.token_hex(32)
    if env("APP_ENV") == "production" and (
        not all(
            env(k)
            for k in ["JWT_SECRET_KEY", "MONGODB_URI", "GROQ_API_KEY", "FRONTEND_URL"]
        )
        or len(secret) < 32
    ):
        raise ValueError("Production configuration incomplete")
    db = store or Store(env("MONGODB_URI"), env("LOCAL_DB", "demo.sqlite"))

    @asynccontextmanager
    async def lifespan(app):
        await db.init()
        if env("ADMIN_EMAIL") and env("ADMIN_PASSWORD"):
            email = env("ADMIN_EMAIL").lower()
            await db.save(
                "users",
                email,
                dict(
                    email=email, role="admin", password=ph.hash(env("ADMIN_PASSWORD"))
                ),
            )
        if not Path("intent.joblib").exists():
            train()
        app.state.model = joblib.load("intent.joblib")
        app.state.c = (await db.get("service_catalogue", "current") or {}).get(
            "data", read("catalogue.json")
        )
        await db.save("service_catalogue", "current", dict(data=app.state.c))
        app.state.index = Index(app.state.c)
        for n, d in enumerate(app.state.index.chunks):
            await db.save("knowledge_sources", str(n), d)
        await db.save(
            "model_evaluations", "current", read("../data/evaluation/models.json")
        )
        yield
        if db.client:
            await db.client.close()

    app = FastAPI(title="ScopeAI", lifespan=lifespan)

    @app.exception_handler(RequestValidationError)
    async def validation_error(req, exc):
        return JSONResponse(
            {
                "detail": "Invalid field: "
                + ", ".join(str(x["loc"][-1]) for x in exc.errors() if x["loc"])
            },
            422,
        )

    hits = defaultdict(deque)

    write_locks = [asyncio.Lock() for _ in range(128)]

    @app.middleware("http")
    async def guard(req: Request, call_next):
        auth = req.url.path in ["/api/auth/login", "/api/auth/register"]
        q = hits[(req.client.host, auth)]
        now = time.monotonic()
        while q and q[0] < now - 60:
            q.popleft()
        if len(q) >= (20 if auth else 180):
            return JSONResponse({"detail": "Retry in one minute"}, 429)
        q.append(now)
        if (
            int(req.headers.get("content-length") or 0)
            > (int(env("MAX_UPLOAD_SIZE_MB", "10")) + 1) * 1048576
        ):
            return JSONResponse({"detail": "File too large"}, 413)
        try:
            ids = [part for part in req.url.path.split("/") if len(part) == 24]
            if ids and req.method in {"POST", "DELETE", "PUT", "PATCH"}:
                async with write_locks[hash(ids[0]) % len(write_locks)]:
                    return await asyncio.wait_for(call_next(req), 60)
            return await asyncio.wait_for(call_next(req), 60)
        except Exception:
            return JSONResponse(
                {"detail": "Processing failed. Check configuration and retry."}, 503
            )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[env("FRONTEND_URL", "http://localhost:5173")],
        allow_headers=["*"],
        expose_headers=["Retry-After"],
        allow_methods=["*"],
    )

    async def user(token=Depends(HTTPBearer())):
        try:
            key = jwt.decode(token.credentials, secret, algorithms=["HS256"])["sub"]
        except jwt.PyJWTError:
            raise HTTPException(401, "Session expired")
        d = await db.get("users", key)
        if not d:
            raise HTTPException(401)
        return dict(email=key, role=d["role"])

    def admin(u=Depends(user)):
        if u["role"] != "admin":
            raise HTTPException(403)
        return u

    @app.get("/api/health")
    @app.get("/api/health/ready")
    async def health():
        await db.get("service_catalogue", "current")
        return dict(
            ai="Groq" if env("GROQ_API_KEY") else "Offline rules",
            database="Atlas" if db.client else "Local SQLite",
            retrieval=app.state.index.mode,
        )

    @app.post("/api/auth/{mode}")
    async def login(mode: str, x: Credentials):
        email = x.email.lower()
        if mode == "register":
            try:
                await db.save(
                    "users",
                    email,
                    dict(
                        email=email,
                        password=await asyncio.to_thread(ph.hash, x.password),
                        role="client",
                    ),
                    True,
                )
            except (DuplicateKeyError, sqlite3.IntegrityError):
                raise HTTPException(409, "Email already registered")
        elif mode != "login":
            raise HTTPException(404)
        d = await db.get("users", email)
        try:
            if not d or not await asyncio.to_thread(
                ph.verify, d["password"], x.password
            ):
                raise HTTPException(401, "Invalid credentials")
        except VerifyMismatchError:
            raise HTTPException(401, "Invalid credentials")
        return dict(
            token=jwt.encode(
                dict(
                    sub=email,
                    exp=int(time.time())
                    + 60 * int(env("ACCESS_TOKEN_EXPIRE_MINUTES", "60")),
                ),
                secret,
            ),
            email=email,
            role=d["role"],
        )

    @app.get("/api/auth/me")
    async def me(u=Depends(user)):
        return u

    @app.get("/api/catalogue")
    def catalogue():
        return app.state.c

    @app.put("/api/admin/catalogue")
    async def update(x: Change, u=Depends(admin)):
        if x.offer > x.regular:
            raise HTTPException(422, "Check offer")
        c = json.loads(json.dumps(app.state.c))
        c["version"] += 1
        c["availability"] = x.availability
        c["packages"][x.index].update(x.model_dump(exclude={"index", "availability"}))
        c["effective"] = str(date.today())
        c["verified"] = None
        await db.save("service_catalogue", str(c["version"]), dict(data=c))
        await db.save("service_catalogue", "current", dict(data=c))
        await db.save("audit_logs", uid(), dict(owner=u["email"], version=c["version"]))
        app.state.c = c
        return await reindex(u)

    @app.post("/api/admin/knowledge/reindex")
    async def reindex(u=Depends(admin)):
        app.state.index = await asyncio.to_thread(Index, app.state.c)
        for n, d in enumerate(app.state.index.chunks):
            await db.save("knowledge_sources", str(n), d)
        return app.state.c

    @app.get("/api/admin/evaluations")
    async def evaluation(u=Depends(admin)):
        return await db.get("model_evaluations", "current")

    async def owned(sid, u):
        s = await db.get("discovery_sessions", sid)
        if not s or s["owner"] != u["email"] and u["role"] != "admin":
            raise HTTPException(404, "Project unavailable")
        if s.get("estimate") and (
            app.state.c["availability"] == "Exhausted"
            or s["estimate"]["version"] != app.state.c["version"]
        ):
            s["estimate"].update(
                conditional=None, offer_base=None, promotional_gap=None
            )
        return refresh_offer(s)

    async def save(s):
        s["document_count"] = len(s["docs"])
        await db.save("discovery_sessions", s["sid"], s)
        await db.save(
            "leads",
            s["sid"],
            {
                k: v
                for k, v in s.items()
                if k not in ["messages", "docs", "refs", "_id"]
            },
        )

    @app.post("/api/sessions")
    async def new(demo: bool = False, u=Depends(user)):
        s = dict(
            sid=uid(),
            title="New discovery",
            owner=u["email"],
            demo=demo,
            messages=[],
            docs=[],
            scope=Scope().model_dump(),
            stage="New",
            versions=[],
            created=time.time(),
            latencies=[],
        )
        await save(s)
        return s

    @app.get("/api/sessions")
    async def sessions(
        q: str = "", page: int = Query(default=1, ge=1), u=Depends(user)
    ):
        a = await db.rows("leads", owner=u["email"])
        return [s for s in a if q.lower() in s["title"].lower()][
            (page - 1) * 30 : page * 30
        ]

    @app.get("/api/admin/leads")
    async def leads(u=Depends(admin)):
        return await db.rows("leads")

    @app.get("/api/sessions/{sid}")
    async def get(sid: str, u=Depends(user)):
        return await owned(sid, u)

    @app.delete("/api/sessions/{sid}")
    async def delete(sid: str, u=Depends(user)):
        await owned(sid, u)
        for k in "discovery_sessions messages documents requirements proposals proposal_versions leads ai_usage audit_logs".split():
            await db.delete(k, sid)
        return True

    async def process(s, text="", edit=None, doc=None, request_id=None):
        trace = dict(
            request_id=request_id or uid(),
            session=s["sid"],
            attempted=False,
            model=env("GROQ_MODEL"),
            status="not called",
            tokens=None,
            validated=None,
            persisted=False,
            pricing=False,
            route="incomplete",
            changed=[],
            recommendation=None,
        )
        started = time.monotonic()
        try:
            result = await execute(s, text, edit, doc, trace)
            trace.update(
                persisted=True,
                intent=result["intent"],
                route=result["status"],
                changed=result["changes"],
                recommendation=result["estimate"]["package"],
                pricing=True,
            )
            return result
        finally:
            if env("APP_ENV") == "development":
                trace["latency_ms"] = round((time.monotonic() - started) * 1000)
                print(json.dumps(trace), flush=True)

    async def execute(s, text, edit, doc, trace):
        start = time.monotonic()
        scope_before = s["scope"]
        scope = edit.scope if edit else Scope(**s["scope"])
        if not edit and "summary_line" not in s:
            for m in s["messages"]:
                corrections(scope, client_text(m["text"]))
        if len(s["messages"]) >= 70:
            raise HTTPException(422, "Please create a new discovery after 70 turns.")
        if edit:
            s.update(override=edit.override, summary=edit.summary)
        try:
            result = await analyze(
                scope,
                text,
                s.get("key", ""),
                app.state.index,
                app.state.c,
                app.state.model,
                s.get("override"),
                "edit" if edit else "chat",
                history=s["messages"],
                trace=trace,
                document=bool(doc),
            )
        except AnalysisError as exc:
            raise HTTPException(
                exc.status,
                str(exc),
                headers={"Retry-After": str(exc.retry_after)}
                if exc.retry_after
                else None,
            ) from None
        except RuntimeError:
            raise HTTPException(
                502, "Analysis unavailable. Check Groq access or retry later."
            )
        s.update(result)
        if edit or result["scope"] != scope_before or not s.get("current"):
            s["stage"] = (
                "Discovery in progress" if s["key"] else "Requirements collected"
            )
            s["current"] = None
        if result.get("intent") == "proposal" and not s.get("current"):
            pid = uid()
            s["versions"].append(pid)
            s.update(stage="Proposal generated", current=pid)
            snapshot = {k: v for k, v in s.items() if k not in ["_id", "messages", "docs"]}
            snapshot.update(pid=pid, date=str(date.today()))
            await db.save("proposal_versions", pid, snapshot)
            await db.save("proposals", s["sid"], snapshot)
        if not edit and result["scope"] != scope_before:
            s["summary"] = ""
        ref = dict(owner=s["owner"], sid=s["sid"])
        if doc:
            s["docs"].append(doc)
            await db.save("documents", uid(), dict(**ref, **doc))
        turn = dict(
            request_id=trace["request_id"],
            document=bool(doc),
            used_groq=result["used_groq"],
            text=text or "Brief updated",
            reply=s["reply"],
            intent=s["intent"],
        )
        s["messages"].append(turn)
        s["revision"] = len(s["messages"])
        latency = round((time.monotonic() - start) * 1000)
        s["latencies"].append(latency)
        await db.save("messages", uid(), dict(**ref, **turn))
        await db.save("requirements", uid(), dict(**ref, data=s["scope"]))
        await db.save(
            "ai_usage",
            uid(),
            dict(
                **ref,
                ms=latency,
                tokens=trace["tokens"],
                attempted=trace["attempted"],
                validated=trace["validated"],
                model=env("GROQ_MODEL") if s["used_groq"] else "rules",
            ),
        )
        await save(s)
        return s

    @app.post("/api/sessions/{sid}/chat")
    async def chat(sid: str, x: Turn, u=Depends(user)):
        s = await owned(sid, u)
        if x.request_id and any(
            m.get("request_id") == x.request_id for m in s["messages"]
        ):
            return s
        if x.revision is not None and x.revision != len(s["messages"]):
            raise HTTPException(
                409, "Another turn changed this project. Refresh before sending."
            )
        return await process(s, x.text, request_id=x.request_id)

    @app.put("/api/requirements/{sid}")
    async def edit(sid: str, x: Edit, u=Depends(user)):
        if x.override is not None and u["role"] != "admin":
            raise HTTPException(403)
        session = await owned(sid, u)
        if x.revision is not None and x.revision != len(session["messages"]):
            raise HTTPException(409, "The brief changed. Reload before editing.")
        return await process(session, edit=x)

    @app.post("/api/sessions/{sid}/upload")
    async def upload(
        sid: str,
        file: UploadFile,
        revision: int | None = None,
        request_id: str | None = Query(None, pattern=r"^[a-zA-Z0-9-]{8,64}$"),
        u=Depends(user),
    ):
        s = await owned(sid, u)
        if request_id and any(m.get("request_id") == request_id for m in s["messages"]):
            return s
        if revision is not None and revision != len(s["messages"]):
            raise HTTPException(409, "The brief changed. Refresh before uploading.")
        limit = int(env("MAX_UPLOAD_SIZE_MB", "10")) * 1048576
        b = await file.read(limit + 1)
        if len(b) > limit:
            raise HTTPException(413, "Upload too large")
        try:
            t, n = await asyncio.to_thread(parse, file.filename, b)
        except RuntimeError:
            raise HTTPException(
                422, "Unreadable scan. Enable Tesseract OCR or upload text."
            )
        except Exception:
            raise HTTPException(422, "Invalid or unsupported document")
        if not t.strip() or len(t) > 24000:
            raise HTTPException(422, "Use 1–24,000 characters and up to 50 PDF pages.")
        brief = client_text(t)
        if not brief:
            raise HTTPException(
                422,
                "This looks like a proposal or reference document. Upload the original client brief or paste the client requirements in chat.",
            )
        return await process(
            s,
            brief,
            request_id=request_id,
            doc=dict(name=file.filename, pages=n, text=t),
        )

    @app.post("/api/sessions/{sid}/proposal")
    async def proposal(sid: str, u=Depends(user)):
        s = await owned(sid, u)
        if not s.get("estimate") or s["estimate"]["version"] != app.state.c["version"]:
            raise HTTPException(409, "Save scope to refresh pricing")
        pid = uid()
        s["versions"].append(pid)
        s.update(stage="Proposal generated", current=pid)
        p = {k: v for k, v in s.items() if k not in ["_id", "messages", "docs"]}
        p.update(pid=pid, date=str(date.today()))
        await db.save("proposal_versions", pid, p)
        await db.save("proposals", sid, p)
        await save(s)
        return s

    @app.patch("/api/admin/leads/{sid}")
    async def review(sid: str, stage: str, u=Depends(admin)):
        s = await owned(sid, u)
        if (
            stage not in stages
            or stage in ["Approved", "Rejected", "Proposal generated"]
            and not s.get("current")
        ):
            raise HTTPException(422, "Generate current proposal first")
        if stage == "Approved" and (
            s["scope"]["contradictions"]
            or s["estimate"]["unknown"]
            or s["estimate"]["version"] != app.state.c["version"]
        ):
            raise HTTPException(409, "Resolve conflicts and unpriced work first")
        s["stage"] = stage
        await save(s)
        await db.save(
            "audit_logs",
            uid(),
            dict(owner=u["email"], sid=sid, stage=stage, pid=s.get("current")),
        )
        return s

    @app.get("/api/proposals/{pid}/{fmt}")
    async def download(pid: str, fmt: str, u=Depends(user)):
        p = await db.get("proposal_versions", pid)
        if not p:
            raise HTTPException(404)
        await owned(p["sid"], u)
        refresh_offer(p)
        if app.state.c["availability"] == "Exhausted":
            p["estimate"].update(
                conditional=None, offer_base=None, promotional_gap=None
            )
        a = sections(p)
        if fmt == "preview":
            return a
        if fmt == "pdf":
            return Response(
                await asyncio.to_thread(render, p), media_type="application/pdf"
            )
        if fmt == "json":
            return p["scope"]
        if fmt == "csv":
            out = StringIO()
            csv.writer(out).writerows(costs(p["estimate"]))
            return Response(out.getvalue(), media_type="text/csv")
        if fmt == "email":
            return Response(
                "Subject: "
                + p["estimate"]["package"]
                + " — next steps\n\nHello, please review the preliminary brief. Could you confirm these open items? "
                + a["Open questions"]
                + "\n"
                + a["Next steps"],
                media_type="text/plain",
            )
        if fmt not in ["BRD", "SRS"]:
            raise HTTPException(404)
        keys = list(a)[:4] + list(a)[7:] if fmt == "BRD" else list(a)[3:]
        return Response(
            fmt + "\n\n" + "\n\n".join(k + "\n" + a[k] for k in keys),
            media_type="text/plain",
        )

    return app


app = create()
