import Markdown from "react-markdown";
import React, { useState as state, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  Link,
  useNavigate,
  useLocation,
  Navigate,
} from "react-router-dom";
import {
  QueryClient,
  QueryClientProvider,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { motion } from "framer-motion";
import {
  ArrowRight,
  ArrowUp,
  Plus,
  FileText,
  Upload,
  Layers,
  MessageSquareText,
  Sparkles,
  ChevronRight,
  Settings,
  History,
  LayoutDashboard,
  Book,
  ChartLine,
  LogOut,
  Check,
  Paperclip,
  Trash2,
  Users,
  ShieldCheck,
  ScanText,
  CircleCheck,
  Download,
  ShoppingBag,
} from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
} from "recharts";
import "@fontsource/inter/400.css";
import "@fontsource/inter/500.css";
import "@fontsource/inter/600.css";
import "@fontsource/inter/700.css";
import "./style.css";
import { api, account, money, save } from "./api";
import examples from "./examples.json";
import { Button as B } from "./button";
const names = [
  "Motorcycle store",
  "Dental clinic",
  "SaaS startup",
  "Restaurant",
  "Institute",
  "Redesign",
  "Marketplace",
  "Conflicting payments",
  "Future features",
  "Injection test",
];
const query = (url: string) =>
  useQuery({
    queryKey: [url],
    queryFn: () => api(url),
    enabled: !!url,
    retry: false,
  });
const pretty = (x: string) => x.replaceAll("_", " ");
const show = (v: any) =>
  Array.isArray(v)
    ? v.join(", ") || "—"
    : v == null
      ? "Unknown"
      : typeof v === "object"
        ? JSON.stringify(v)
        : String(v);
function Logo() {
  return (
    <Link to="/" className="logo">
      <svg viewBox="0 0 40 40" width="36">
        <rect width="40" height="40" rx="12" fill="#5445ec" />
        <path
          d="M9 17V10H16M24 10H31V17M31 23V30H24M16 30H9V23"
          stroke="white"
          strokeWidth="2.6"
          fill="none"
        />
        <circle cx="20" cy="20" r="5" fill="white" />
      </svg>
      Scope<span>AI</span>
    </Link>
  );
}
function Selector({ i, set }: { i: number; set: any }) {
  return (
    <select
      aria-label="Demo scenario"
      value={i}
      onChange={(e) => set(+e.target.value)}
    >
      {names.map((x, j) => (
        <option key={j} value={j}>
          {x}
        </option>
      ))}
    </select>
  );
}
function Home({ start }) {
  const [i, set] = state(0);
  return (
    <>
      <header>
        <Logo />
        <nav>
          <a href="#features">Features</a>
          <a href="#how">How it works</a>
          <button onClick={() => start(i)}>Try demo</button>
        </nav>
        <B
          variant="outline"
          onClick={() =>
            (location.href = account() ? "/history" : "/admin-login")
          }
        >
          {account() ? "Workspace" : "Admin login"} <ArrowRight />
        </B>
      </header>
      <main className="home">
        <section className="hero">
          <div>
            <small>
              <Sparkles /> CYNBIT &nbsp; / &nbsp; AI DISCOVERY
            </small>
            <h1>
              Turn conversations into <span>project-ready</span> proposals.
            </h1>
            <p>
              Describe your business idea, discover the right technology
              solution and generate an intelligent project brief in minutes.
            </p>
            <div className="actions">
              <B onClick={() => start()}>
                Start AI Discovery <ArrowRight />
              </B>
              <B variant="outline" onClick={() => start(-1, "upload")}>
                <Upload /> Upload Requirements
              </B>
            </div>
            <p className="note">
              Independent internship prototype ·{" "}
              <Link to="/login">Client sign in</Link>
            </p>
          </div>
          <div className="gridbg">
            <motion.div
              initial={{ y: 10, opacity: 0 }}
              animate={{ y: 0, opacity: 1 }}
              className="sample panel"
            >
              <div className="row">
                <strong>
                  <MessageSquareText /> Discovery preview
                </strong>
                <em>Sample</em>
              </div>
              <Selector i={i} set={set} />
              <div className="bubble">{examples[i]}</div>
              <strong>
                <Sparkles /> ScopeAI
              </strong>
              <p>
                {
                  [
                    "How soon do you want to launch your store?",
                    "When should the clinic site go live?",
                    "Which subscription tiers will you support?",
                    "Do you have a budget in mind?",
                    "How many students need access?",
                    "Which platform hosts your site?",
                    "Do you need multiple sellers?",
                    "Should customers pay online or offline?",
                    "How many pages will you need?",
                    "What is your target budget?",
                  ][i]
                }
              </p>
              <div className="row bottom">
                <span>Explore {names.length} scenarios</span>
                <B variant="ghost" onClick={() => start(i)}>
                  Run analysis <ArrowRight />
                </B>
              </div>
            </motion.div>
          </div>
        </section>
        <section id="features">
          <small>FEATURES</small>
          <h2>One workspace for project discovery</h2>
          <div className="cards">
            {[
              [
                MessageSquareText,
                "Guided discovery",
                "Start with a short conversation and fill in missing details.",
              ],
              [
                ScanText,
                "Document analysis",
                "Extract requirements from PDF, Word or text files.",
              ],
              [
                Layers,
                "Scope and pricing",
                "Compare package limits, add-ons and open costs.",
              ],
              [
                FileText,
                "Proposal builder",
                "Edit your brief and export a versioned proposal.",
              ],
            ].map(([Icon, title, p]: any) => (
              <article className="panel" key={title}>
                <Icon />
                <h3>{title}</h3>
                <p>{p}</p>
              </article>
            ))}
          </div>
        </section>
        <section id="how">
          <small>HOW IT WORKS</small>
          <h2>Describe your project, review the scope, then export.</h2>
          <B onClick={() => start()}>
            Start AI Discovery <ArrowRight />
          </B>
        </section>
      </main>
    </>
  );
}
function Login({ admin, run }) {
  const [reg, set] = state(false),
    { register, handleSubmit } = useForm();
  return (
    <main className="login panel">
      <Logo />
      <h2>{admin ? "Admin login" : reg ? "Create account" : "Client login"}</h2>
      <form
        onSubmit={handleSubmit((x) =>
          run(async () => {
            z.object({ email: z.email(), password: z.string().min(8) }).parse(
              x,
            );
            const d = await api("/auth/" + (reg ? "register" : "login"), x);
            if (admin && d.role != "admin")
              throw Error("Admin account required");
            localStorage.setItem("account", JSON.stringify(d));
            location.href = admin ? "/admin" : "/history";
          }),
        )}
      >
        <label>
          Email
          <input type="email" required {...register("email")} />
        </label>
        <label>
          Password
          <input
            type="password"
            required
            minLength={8}
            {...register("password")}
          />
        </label>
        <B>{reg ? "Register" : "Sign in"}</B>
      </form>
      {!admin && (
        <button onClick={() => set(!reg)}>
          {reg ? "Back to login" : "Create an account"}
        </button>
      )}
    </main>
  );
}
const tabs = [
  "discovery",
  "upload",
  "requirements",
  "package",
  "estimate",
  "proposal",
];
function Brief({ s }) {
  const r = s.scope,
    e = s.estimate,
    score = e?.completeness ?? 0;
  return (
    <aside className="brief">
      <h3>
        <ScanText /> Live requirements
      </h3>
      <div className="row">
        Completeness <b>{score}%</b>
      </div>
      <progress max="100" value={score} />
      {[
        "industry",
        "location",
        "objective",
        "booking_mode",
        "project_type",
        "budget_max",
        "deadline",
        ...(r.shopping_cart
          ? ["product_count"]
          : e?.package === "Custom Web Application"
            ? []
            : ["required_pages"]),
        "integrations",
        "excluded_features",
        "future_features",
        "optional_features",
        "required_features",
        "missing_information",
        "contradictions",
      ]
        .filter((k) => r[k]?.length !== 0 && r[k] != null)
        .map((k) => (
          <div className="fact" key={k + JSON.stringify(r[k])}>
            <label>{pretty(k)}</label>
            {k == "budget_max" ? money(r[k]) : pretty(show(r[k]))}
          </div>
        ))}
      {s.suggestions?.length > 0 && (
        <p>Ideas to consider · {s.suggestions.join(" · ")}</p>
      )}
      <Link to={"/requirements/" + s.sid}>Edit requirements</Link>
      {e && (
        <div className="tint">
          <small>
            {e.readiness === "More details needed"
              ? "PROVISIONAL FIT"
              : "RECOMMENDATION"}
          </small>
          <h3>{e.regular ? e.package : "Exploring options"}</h3>
          {e.regular && <>Regular minimum {money(e.regular)}</>}
          <p>
            Commercial approval ·{" "}
            {s.stage === "Approved" ? "Approved" : "Pending"}
          </p>
          <p>Scope · {e.compatibility}</p>
          <p>Budget · {e.budget}</p>
          <p>Proposal · {e.readiness}</p>
          <p>{[...e.risks, ...e.unknown].join(" · ")}</p>
        </div>
      )}
    </aside>
  );
}
function Project({ s, page, act, busy, admin }) {
  const [msg, set] = state(""),
    [i, choose] = state(0),
    [progress, track] = state(0),
    end = useRef(null),
    nav = useNavigate();
  const id = "/sessions/" + s.sid,
    e = s.estimate,
    go = (p) => nav("/" + p + "/" + s.sid);
  useEffect(() => {
    end.current?.scrollIntoView({ block: "nearest" });
  }, [s.messages.length, page, busy]);
  const [pending, waitForReply] = state(""),
    [failure, fail] = state<any>(null);
  useEffect(() => {
    if (failure?.seconds > 0) {
      const timer = setTimeout(
        () => fail({ ...failure, seconds: failure.seconds - 1 }),
        1000,
      );
      return () => clearTimeout(timer);
    }
  }, [failure]);
  function send(
    text,
    request_id = crypto.randomUUID(),
    revision = s.messages.length,
  ) {
    if (text.trim() && !busy)
      act(async () => {
        fail(null);
        waitForReply(text);
        try {
          const result = await api(id + "/chat", {
            text,
            request_id,
            revision,
          });
          client.setQueryData([id], result);
          set((old) => (old === text ? "" : old));
        } catch (err: any) {
          if (err.status === 409)
            await client.invalidateQueries({ queryKey: [id] });
          fail({
            reason: err.message,
            seconds: err.seconds,
            retry:
              err.status === 409
                ? null
                : () => send(text, request_id, revision),
          });
        } finally {
          waitForReply("");
        }
      });
  }
  const retry = failure && (
    <div role="alert">
      {failure.reason}{" "}
      {failure.retry && (
        <B disabled={busy || failure.seconds > 0} onClick={failure.retry}>
          Retry{failure.seconds > 0 ? " in " + failure.seconds + "s" : ""}
        </B>
      )}
    </div>
  );
  function upload(
    file,
    requestId = crypto.randomUUID(),
    revision = s.messages.length,
  ) {
    if (!file || busy) return;
    fail(null);
    act(() =>
      new Promise<void>((resolve, reject) => {
        track(0);
        let xhr = new XMLHttpRequest(),
          fd = new FormData();
        fd.append("file", file);
        xhr.open(
          "POST",
          (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api") +
            id +
            "/upload?revision=" +
            revision +
            "&request_id=" +
            requestId,
        );
        xhr.setRequestHeader("Authorization", "Bearer " + account().token);
        xhr.upload.onprogress = (e) =>
          track(Math.round((e.loaded / e.total) * 100));
        xhr.responseType = "json";
        xhr.timeout = 70000;
        xhr.ontimeout = () =>
          reject(
            Error("Analysis timed out. Check project history before retrying."),
          );
        xhr.onload = () => {
          if (xhr.status === 200) {
            client.setQueryData([id], xhr.response);
            resolve();
          } else
            reject(
              Object.assign(Error(xhr.response?.detail || "Upload failed."), {
                seconds: Number(xhr.getResponseHeader("Retry-After")),
              }),
            );
        };
        xhr.onerror = () => reject(Error("Upload failed"));
        xhr.send(fd);
      }).catch((err) =>
        fail({
          reason: err.message,
          seconds: err.seconds,
          retry: () => upload(file, requestId, revision),
        }),
      ),
    );
  }
  const input = (
    <input
      hidden
      type="file"
      accept=".pdf,.docx,.txt"
      disabled={busy}
      onChange={(e) => {
        upload(e.target.files?.[0]);
        e.target.value = "";
      }}
    />
  );
  return (
    <>
      <div className="row">
        <h2>
          {s.demo ? "Demo · " : ""}
          {s.title.slice(0, 46)}
        </h2>
        <em>{s.stage}</em>
      </div>
      <div className="tabs">
        {tabs.map((t) => (
          <Link
            className={t == page ? "active" : ""}
            key={t}
            to={"/" + t + "/" + s.sid}
          >
            {t}
          </Link>
        ))}
      </div>
      {admin && (
        <div className="row panel">
          Lead stage
          <select
            value={s.stage}
            onChange={(ev) =>
              act(() =>
                api(
                  "/admin/leads/" +
                    s.sid +
                    "?stage=" +
                    encodeURIComponent(ev.target.value),
                  null,
                  "PATCH",
                ),
              )
            }
          >
            {[
              "New",
              "Discovery in progress",
              "Requirements collected",
              "Proposal generated",
              "Under review",
              "Approved",
              "Rejected",
              "Converted",
              "Closed",
            ].map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        </div>
      )}
      <div className="workspace">
        <section className="panel">
          {page == "discovery" ? (
            <div className="chat">
              <div className="messages">
                <strong>
                  <Sparkles /> ScopeAI
                </strong>
                <p>
                  What would you like to build? Tell me about your business and
                  what your customers should be able to do.
                </p>
                {!s.messages.length && (
                  <div className="row">
                    <Selector i={i} set={choose} />
                    <B variant="outline" onClick={() => set(examples[i])}>
                      Insert example
                    </B>
                  </div>
                )}
                {s.messages.map((m, j) => (
                  <div key={j}>
                    <div className="bubble">{m.text}</div>
                    <strong>
                      <Sparkles /> ScopeAI{" "}
                      {m.used_groq === false && (
                        <small>
                          {" "}
                          · {m.document ? "Document review" : "Scope review"}
                        </small>
                      )}
                    </strong>
                    <Markdown
                      skipHtml
                      disallowedElements={["img", "a"]}
                      unwrapDisallowed
                    >
                      {m.reply}
                    </Markdown>
                    {["proposal", "download", "modification"].includes(
                      m.intent,
                    ) &&
                      j === s.messages.length - 1 &&
                      e && (
                        <section className="tint">
                          <small>Preliminary proposal</small>
                          <h3>{e.package}</h3>
                          <p>{s.summary_line}</p>
                          <p>{s.scope.required_features.join(" · ")}</p>
                          <div>
                            Regular minimum {money(e.regular)} · Budget
                            difference {money(e.difference)}
                          </div>
                          <p>
                            {[
                              ...e.risks,
                              ...e.unknown,
                              ...s.scope.missing_information.map(pretty),
                            ].join(" · ") || "Subject to final review"}
                          </p>
                          <div className="actions">
                            <B
                              variant="outline"
                              onClick={() => go("requirements")}
                            >
                              Review Requirements
                            </B>
                            <B
                              disabled={busy}
                              onClick={() =>
                                act(async () => {
                                  await api(id + "/proposal", {});
                                  go("proposal");
                                })
                              }
                            >
                              Generate Proposal
                            </B>
                            <B
                              variant="outline"
                              onClick={() =>
                                document.querySelector("textarea")?.focus()
                              }
                            >
                              Refine Scope
                            </B>
                            <B
                              variant="outline"
                              onClick={() =>
                                send("Can you suggest cheaper alternatives?")
                              }
                            >
                              Explore Alternatives
                            </B>
                            <B
                              variant="outline"
                              onClick={() =>
                                act(async () => {
                                  const pid =
                                    s.current ||
                                    (await api(id + "/proposal", {})).current;
                                  save(
                                    await api(
                                      "/proposals/" + pid + "/pdf",
                                      undefined,
                                      "GET",
                                      true,
                                    ),
                                    "proposal.pdf",
                                  );
                                })
                              }
                            >
                              Download PDF
                            </B>
                            <B variant="outline" onClick={() => go("estimate")}>
                              View Estimate
                            </B>
                          </div>
                        </section>
                      )}
                  </div>
                ))}
                {pending && (
                  <>
                    <div className="bubble">{pending}</div>
                    <p role="status">ScopeAI is reviewing your message…</p>
                  </>
                )}
                <div ref={end} />
              </div>
              {retry}
              {busy && !pending && progress > 0 && (
                <p role="status">Reviewing attachment…</p>
              )}
              {s.key && (
                <div className="actions">
                  {[
                    ...({
                      booking_mode: [
                        "Manual confirmation",
                        "Real-time booking",
                      ],
                      shopping_cart: ["Purchase directly", "Browse only"],
                      payment_gateway: ["UPI", "Cash on delivery only"],
                      whatsapp_automation: [
                        "Contact button",
                        "Automated messages",
                      ],
                    }[s.key] || []),
                    "Skip",
                  ].map((t) => (
                    <B key={t} variant="outline" onClick={() => send(t)}>
                      {t}
                    </B>
                  ))}
                </div>
              )}
              <form
                className="composer"
                onSubmit={(ev) => {
                  ev.preventDefault();
                  send(msg);
                }}
              >
                <textarea
                  placeholder="Describe your project…"
                  value={msg}
                  disabled={!!pending}
                  onChange={(ev) => set(ev.target.value)}
                  onKeyDown={(ev) => {
                    if (ev.key == "Enter" && !ev.shiftKey) {
                      ev.preventDefault();
                      send(msg);
                    }
                  }}
                />
                <div className="row">
                  <label>
                    <Paperclip /> Attach file{input}
                  </label>
                  <B disabled={busy || !msg.trim()} aria-label="Send">
                    <ArrowUp />
                  </B>
                </div>
              </form>
            </div>
          ) : page == "upload" ? (
            <>
              <h2>Document analysis</h2>
              {retry}
              <label
                className="drop"
                onDragOver={(ev) => ev.preventDefault()}
                onDrop={(ev) => {
                  ev.preventDefault();
                  upload(ev.dataTransfer.files[0]);
                }}
              >
                <Upload /> Drop a file or click to browse
                <p>PDF, DOCX or TXT · 10 MB · 24,000 characters</p>
                {input}
              </label>
              {busy && (
                <div role="status">
                  {progress === 100 ? "Analysing requirements…" : "Uploading…"}
                  <progress value={progress} max="100" />
                </div>
              )}
              {s.docs.map((d, i) => (
                <details key={i} open>
                  <summary>
                    {d.name} · {d.pages ? d.pages + " pages · " : ""}Analysed
                  </summary>
                  <pre>{d.text}</pre>
                </details>
              ))}
              <B onClick={() => go("discovery")}>Continue with AI Discovery</B>
            </>
          ) : page == "requirements" ? (
            <Editor key={s.updated} {...{ s, admin, act }} />
          ) : !e ? (
            <p>Start a discovery or upload a brief to see this section.</p>
          ) : page == "package" ? (
            <>
              <small>{s.status}</small>
              <h2>
                {e.package === "Needs Clarification"
                  ? "Scope under review"
                  : e.package}
              </h2>
              <p>{e.reason}</p>
              <h3>Included</h3>
              <p>{e.included}</p>
              <h3>Alternative</h3>
              <p>{e.alternative}</p>
              {admin && <p>ML intent · {s.pred}</p>}
              <B onClick={() => go("estimate")}>
                View estimate <ArrowRight />
              </B>
            </>
          ) : (
            <>
              <small>PRELIMINARY · REVIEW REQUIRED</small>
              <h2>
                {e.package === "Needs Clarification"
                  ? "Scope under review"
                  : e.package}
              </h2>
              {page == "proposal" && (
                <>
                  <p>
                    {s.summary ||
                      s.summary_line ||
                      s.scope.business_description}
                  </p>
                  <p>{e.included}</p>
                  <Link to={"/requirements/" + s.sid}>
                    Edit scope & summary
                  </Link>
                </>
              )}
              {[
                ["Regular package", e.base],
                ...e.items.map((x) => [
                  x.label +
                    " × " +
                    x.quantity +
                    (x.maximum ? "– " + money(x.maximum) : " onwards"),
                  x.minimum,
                ]),
                ["Regular minimum", e.regular],
                ["Maximum", e.maximum],
                ["Care / month", e.monthly],
                ["Budget less regular minimum", e.difference],
                ["Regular shortfall", e.regular_gap],
                ["Conditional shortfall", e.promotional_gap],
                ...(e.optional_items || []).map((x) => [
                  x.label + " (optional, from)",
                  x.minimum,
                ]),
                ...e.milestones_paise.map((v, i) => [
                  ["Advance", "Design", "Deployment"][i],
                  v / 100,
                ]),
              ].map(([k, v]) => (
                <div key={k} className="row line">
                  {k}
                  <b>{money(v)}</b>
                </div>
              ))}
              {e.conditional && (
                <div className="tint">
                  Conditional minimum {money(e.conditional)} · base{" "}
                  {money(e.offer_base)} · through {e.expiry}, subject to
                  availability
                </div>
              )}
              <p>Budget · {e.budget}</p>
              <p>{e.terms}</p>
              {page == "proposal" ? (
                <>
                  <B onClick={() => act(() => api(id + "/proposal", {}))}>
                    <FileText /> Generate proposal
                  </B>
                  {[...s.versions].reverse().map((pid, i) => (
                    <div key={pid}>
                      <h3>
                        Version {s.versions.length - i}
                        {s.current !== pid ? " · Outdated" : ""}
                      </h3>
                      <Preview pid={pid} />
                      <div className="actions">
                        {["pdf", "BRD", "SRS", "json", "csv", "email"].map(
                          (fmt) => (
                            <B
                              variant="outline"
                              key={fmt}
                              onClick={() =>
                                act(async () =>
                                  save(
                                    await api(
                                      "/proposals/" + pid + "/" + fmt,
                                      undefined,
                                      "GET",
                                      true,
                                    ),
                                    pid +
                                      "-" +
                                      fmt +
                                      "." +
                                      (["BRD", "SRS", "email"].includes(fmt)
                                        ? "txt"
                                        : fmt),
                                  ),
                                )
                              }
                            >
                              <Download />
                              {fmt}
                            </B>
                          ),
                        )}
                      </div>
                    </div>
                  ))}
                </>
              ) : (
                <B onClick={() => go("proposal")}>Preview proposal</B>
              )}
            </>
          )}
          {e && (
            <>
              <div className="warning">
                {[...e.risks, ...e.unknown].join(" · ") ||
                  "Confirm requirements with a reviewer."}
              </div>
              <details>
                <summary>Evidence & sources</summary>
                <pre>{s.scope.evidence.join("\n")}</pre>
                <a href={e.source}>Catalogue v{e.version}</a>
                {s.refs.map((x, i) => (
                  <p key={i}>
                    <a href={x.source}>
                      {x.fact} · {x.score}
                    </a>
                  </p>
                ))}
              </details>
            </>
          )}
        </section>
        <Brief s={s} />
      </div>
    </>
  );
}
function Preview({ pid }) {
  const [open, toggle] = state(false);
  const result = query(open ? "/proposals/" + pid + "/preview" : "");
  return (
    <details onToggle={(ev) => toggle(ev.currentTarget.open)}>
      <summary>Read saved proposal</summary>
      {result.data &&
        Object.entries(result.data).map(([title, value]) => (
          <div key={title}>
            <h3>{title}</h3>
            <p>{String(value)}</p>
          </div>
        ))}
    </details>
  );
}
function Editor({ s, admin, act }) {
  const [r, set] = state(s.scope),
    [summary, change] = state(
      s.summary || s.summary_line || s.scope.business_description || "",
    ),
    [override, pick] = state(s.override ?? "");
  return (
    <form
      onSubmit={(ev) => {
        ev.preventDefault();
        act(() =>
          api(
            "/requirements/" + s.sid,
            {
              scope: r,
              revision: s.messages.length,
              summary,
              override: admin && override !== "" ? Number(override) : null,
            },
            "PUT",
          ),
        );
      }}
    >
      <h3>Requirements review</h3>
      <label>
        Executive summary
        <textarea value={summary} onChange={(e) => change(e.target.value)} />
      </label>
      {admin && (
        <label>
          Package override
          <select value={override} onChange={(e) => pick(e.target.value)}>
            <option value="">Automatic</option>
            {["Launch", "Business", "Pro", "E-commerce", "Custom"].map(
              (v, i) => (
                <option key={v} value={i}>
                  {v}
                </option>
              ),
            )}
          </select>
        </label>
      )}
      <div className="fields">
        {Object.keys(r)
          .filter(
            (k) =>
              ![
                "evidence",
                "missing_information",
                "skipped",
                "currency",
              ].includes(k),
          )
          .map((k) => {
            let num = [
                "required_pages",
                "product_count",
                "budget_min",
                "budget_max",
              ].includes(k),
              bool = [
                "shopping_cart",
                "payment_gateway",
                "authentication",
                "admin_dashboard",
                "whatsapp_integration",
                "whatsapp_automation",
                "cms_required",
                "maintenance_required",
              ].includes(k);
            return (
              <label key={k}>
                {pretty(k)}
                {bool || k == "care" ? (
                  <select
                    value={String(r[k] ?? "")}
                    onChange={(e) =>
                      set({
                        ...r,
                        [k]: e.target.value
                          ? bool
                            ? e.target.value === "true"
                            : e.target.value
                          : null,
                      })
                    }
                  >
                    <option value="">Unknown</option>
                    {(bool
                      ? ["true", "false"]
                      : ["Basic", "Growth", "Priority"]
                    ).map((x) => (
                      <option key={x}>{x}</option>
                    ))}
                  </select>
                ) : (
                  <input
                    type={num ? "number" : "text"}
                    min={0}
                    value={Array.isArray(r[k]) ? r[k].join(",") : (r[k] ?? "")}
                    onChange={(e) => {
                      let v = e.target.value;
                      set({
                        ...r,
                        [k]: Array.isArray(r[k])
                          ? v
                            ? v.split(",")
                            : []
                          : v
                            ? num
                              ? +v
                              : v
                            : null,
                      });
                    }}
                  />
                )}
              </label>
            );
          })}
      </div>
      <B>Save & recalculate</B>
    </form>
  );
}
function Dashboard({ rows, page, act }) {
  const [q, search] = state(""),
    [date, filter] = state(""),
    [demo, toggle] = state(false);
  const data = rows.filter(
    (x) =>
      x.demo == demo &&
      (!date || x.created * 1000 >= Date.parse(date)) &&
      (x.title + x.owner + x.stage).toLowerCase().includes(q.toLowerCase()),
  );
  const valued = data.filter((d) => d.estimate?.regular),
    sum = valued.reduce((a, b) => a + b.estimate.regular, 0),
    ms = data.flatMap((d) => d.latencies);
  function counts(list) {
    return [...new Set<string>(list)].map((name) => ({
      name,
      total: list.filter((v) => v === name).length,
    }));
  }
  return (
    <>
      <div className="row">
        <h2>{page == "admin" ? "Sales overview" : "Lead management"}</h2>
        <B
          onClick={() =>
            save(
              new Blob([
                "Owner,Stage,Regular minimum\n" +
                  data
                    .map((d) =>
                      [
                        d.owner.replace(/^[=+@-]/, "'"),
                        d.stage,
                        d.estimate?.regular,
                      ].join(","),
                    )
                    .join("\n"),
              ]),
              "leads.csv",
            )
          }
        >
          Export CSV
        </B>
      </div>
      <div className="actions">
        <input
          placeholder="Search leads"
          value={q}
          onChange={(e) => search(e.target.value)}
        />
        <input
          type="date"
          value={date}
          onChange={(e) => filter(e.target.value)}
        />
        <B variant="outline" onClick={() => toggle(!demo)}>
          {demo ? "Synthetic demos" : "Client projects"} ↔
        </B>
      </div>
      {page == "admin" && (
        <>
          <div className="cards">
            {Object.entries({
              Enquiries: data.length,
              New: data.filter((d) => d.stage == "New").length,
              "Pending clarification": data.filter((d) => d.key).length,
              "Proposal versions": data.flatMap((d) => d.versions).length,
              Approved: data.filter((d) => d.stage == "Approved").length,
              "Potential minimum": money(sum),
              "Mean estimate": money(
                valued.length ? Math.round(sum / valued.length) : null,
              ),
              "Over budget": data.filter((d) => d.estimate?.difference < 0)
                .length,
              "Analysis runs": ms.length,
              "Mean latency": ms.length
                ? Math.round(ms.reduce((a, b) => a + b) / ms.length) + " ms"
                : "—",
            }).map(([k, v]) => (
              <div className="panel" key={k}>
                {k}
                <h2>{v}</h2>
              </div>
            ))}
          </div>
          {data.length > 0 && (
            <div className="fields">
              {[
                [
                  "Enquiries by day",
                  data
                    .map((d) =>
                      new Date(d.created * 1000).toISOString().slice(0, 10),
                    )
                    .sort(),
                ],
                [
                  "Package distribution",
                  data.map((d) => d.estimate?.package || "Open"),
                ],
                ["Pipeline", data.map((d) => d.stage)],
                [
                  "Requested features",
                  data.flatMap((d) => d.scope.required_features),
                ],
              ].map(([title, list]: any) => (
                <div className="panel" key={title}>
                  <h3>{title}</h3>
                  <ResponsiveContainer width="100%" height={180}>
                    <BarChart data={counts(list)}>
                      <XAxis dataKey="name" fontSize={10} />
                      <YAxis width={26} allowDecimals={false} />
                      <Tooltip />
                      <Bar dataKey="total" fill="#6153ec" radius={5} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ))}
            </div>
          )}
        </>
      )}
      <h3>Recent activity</h3>
      {!data.length && (
        <p>No matching enquiries. Switch project type to see demo sessions.</p>
      )}
      {data.map((d) => (
        <Link className="panel row" key={d.sid} to={"/discovery/" + d.sid}>
          <div>
            {d.title}
            <p>
              {d.owner} · {d.stage} · {d.versions.length} proposals
            </p>
            {d.key && "Missing " + pretty(d.key)}
          </div>
          <ChevronRight />
        </Link>
      ))}
    </>
  );
}
function Catalogue({ c, act }) {
  const [i, set] = state(0),
    p = c.packages[i];
  return (
    <form
      key={i + "-" + c.version}
      className="panel"
      onSubmit={(e) => {
        e.preventDefault();
        let data = Object.fromEntries(new FormData(e.currentTarget));
        act(() => api("/admin/catalogue", { ...data, index: i }, "PUT"));
      }}
    >
      <h2>Knowledge base · v{c.version}</h2>
      <select value={i} onChange={(e) => set(+e.target.value)}>
        {c.packages.map((p, j) => (
          <option key={j} value={j}>
            {p.name}
          </option>
        ))}
      </select>
      {["regular", "offer", "includes"].map((k) => (
        <label key={k}>
          {k}
          <input name={k} defaultValue={p[k]} />
        </label>
      ))}
      <label>
        Offer availability
        <select name="availability" defaultValue={c.availability}>
          <option>Unconfirmed</option>
          <option>Exhausted</option>
        </select>
      </label>
      <p>{c.terms}</p>
      <div className="actions">
        <B>Save new version</B>
        <B
          type="button"
          variant="outline"
          onClick={() => act(() => api("/admin/knowledge/reindex", {}))}
        >
          Reindex sources
        </B>
      </div>
    </form>
  );
}
const client = new QueryClient({
  defaultOptions: { queries: { refetchOnWindowFocus: false } },
});
function App() {
  const nav = useNavigate(),
    [, page, id] = useLocation().pathname.split("/"),
    u = account(),
    admin = u?.role == "admin";
  const [busy, set] = state(false),
    [err, error] = state(""),
    [pg, turn] = state(1);
  const url = id
    ? "/sessions/" + id
    : page == "knowledge"
      ? "/catalogue"
      : page == "evaluation"
        ? "/admin/evaluations"
        : ["admin", "leads"].includes(page)
          ? "/admin/leads"
          : "/sessions?page=" + pg;
  const result = query(u && page && !page.includes("login") ? url : ""),
    health = query("/health"),
    d = result.data;
  async function run(fn) {
    if (busy) return;
    set(true);
    error("");
    try {
      await fn();
      await client.invalidateQueries();
    } catch (e) {
      error(e.message);
    } finally {
      set(false);
    }
  }
  function start(i = -1, p = "discovery") {
    run(async () => {
      if (!account())
        localStorage.setItem(
          "account",
          JSON.stringify({
            ...(await api("/auth/register", {
              email: crypto.randomUUID() + "@example.com",
              password: crypto.randomUUID(),
            })),
            guest: true,
          }),
        );
      let s = await api("/sessions?demo=" + (i >= 0), {});
      nav("/" + p + "/" + s.sid);
      if (i >= 0)
        await api("/sessions/" + s.sid + "/chat", { text: examples[i] });
    });
  }
  let body;
  if (!page) body = <Home start={start} />;
  else if (page.includes("login"))
    body = <Login admin={page == "admin-login"} run={run} />;
  else if (
    !u ||
    (!admin && ["admin", "leads", "knowledge", "evaluation"].includes(page))
  )
    body = <Navigate to="/login" />;
  else
    body = (
      <div className="shell">
        <aside className="side">
          <Logo />
          <B onClick={() => start()}>
            <Plus />
            New discovery
          </B>
          {[
            ["history", "Previous sessions", History],
            ["documents", "Uploaded documents", Paperclip],
            ["saved", "Saved proposals", FileText],
            ...(admin
              ? [
                  ["admin", "Dashboard", LayoutDashboard],
                  ["leads", "Leads", Users],
                  ["knowledge", "Knowledge base", Book],
                  ["evaluation", "AI evaluation", ChartLine],
                ]
              : []),
            ["settings", "Settings", Settings],
          ].map(([key, label, I]: any) => (
            <Link
              key={key}
              className={page == key ? "active" : ""}
              to={"/" + key}
            >
              <I />
              {label}
            </Link>
          ))}
          <button
            onClick={() => {
              localStorage.removeItem("account");
              location.href = "/";
            }}
          >
            <LogOut /> Sign out
          </button>
        </aside>
        <main className="content">
          <div className="row">
            <small>{admin ? "ADMIN" : "DISCOVERY"} WORKSPACE</small>
            <em>{health.data && Object.values(health.data).join(" · ")}</em>
          </div>
          {result.error ? (
            <p>{result.error.message}</p>
          ) : !d ? (
            <div className="animate-pulse panel">Loading workspace…</div>
          ) : id ? (
            <Project key={id} {...{ s: d, page, act: run, busy, admin }} />
          ) : page == "knowledge" ? (
            <Catalogue c={d} act={run} />
          ) : page == "evaluation" ? (
            <div className="panel">
              <h2>Synthetic evaluation</h2>
              {["logistic", "svm"].map((k) => (
                <div key={k}>
                  <h3>
                    {k} {d.selected == k ? "· selected" : ""}
                  </h3>
                  <p>
                    Challenge accuracy{" "}
                    {(100 * d[k].challenge.accuracy).toFixed(1)}% · Macro F1{" "}
                    {d[k].challenge["macro avg"]["f1-score"].toFixed(3)}
                  </p>
                  <details>
                    <summary>Per-class results and errors</summary>
                    <pre>{JSON.stringify(d[k], null, 2)}</pre>
                  </details>
                </div>
              ))}
            </div>
          ) : ["admin", "leads"].includes(page) ? (
            <Dashboard rows={d} page={page} act={run} />
          ) : page == "settings" ? (
            <section className="panel">
              <h2>Settings</h2>
              <p>
                {u.guest
                  ? "Temporary browser session. Access ends on logout or token expiry. Register before starting long-term projects."
                  : u.email}
              </p>
              <B onClick={() => nav("/login")}>Switch account</B>
              <p>
                Use synthetic information. Configured AI sends brief text to
                Groq.
              </p>
            </section>
          ) : (
            <>
              <h2>
                {page == "saved"
                  ? "Saved proposals"
                  : page == "documents"
                    ? "Uploaded documents"
                    : "Project history"}
              </h2>
              {u.guest && (
                <p>
                  Temporary guest access ·{" "}
                  <Link to="/login">
                    Sign in for lasting access before starting another project
                  </Link>
                </p>
              )}
              {!d.length && (
                <p>No projects here yet. Start a discovery to build a brief.</p>
              )}
              {d
                .filter((x) =>
                  page == "saved"
                    ? x.versions.length
                    : page == "documents"
                      ? x.document_count
                      : true,
                )
                .map((x) => (
                  <div className="panel row" key={x.sid}>
                    <Link
                      to={
                        "/" +
                        (page == "saved"
                          ? "proposal"
                          : page == "documents"
                            ? "upload"
                            : "discovery") +
                        "/" +
                        x.sid
                      }
                    >
                      {x.demo ? "Demo · " : ""}
                      {x.title}
                      <p>
                        {x.stage} ·{" "}
                        {new Date(x.updated * 1000).toLocaleString()}
                      </p>
                    </Link>
                    <button
                      aria-label="Delete"
                      onClick={() =>
                        confirm("Delete project and versions?") &&
                        run(() =>
                          api("/sessions/" + x.sid, undefined, "DELETE"),
                        )
                      }
                    >
                      <Trash2 />
                    </button>
                  </div>
                ))}
              <div className="actions">
                <B disabled={pg == 1} onClick={() => turn(pg - 1)}>
                  Previous
                </B>
                <B disabled={d.length < 30} onClick={() => turn(pg + 1)}>
                  Next
                </B>
              </div>
            </>
          )}
        </main>
      </div>
    );
  return (
    <>
      {body}
      {busy && <div className="toast animate-pulse">Processing…</div>}
      {err && (
        <button className="toast" onClick={() => error("")}>
          {err} ×
        </button>
      )}
    </>
  );
}
createRoot(document.getElementById("root")).render(
  <QueryClientProvider client={client}>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </QueryClientProvider>,
);
