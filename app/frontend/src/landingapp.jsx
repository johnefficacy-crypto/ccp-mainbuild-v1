// Career Copilot — landing page main app
// Sections: Hero, How it helps, Eligibility demo, Daily plan, Support, Trust, Exams, Pricing, FAQ,
// Teach or sell, Final call to action, Footer (+ the phone-only "Start free" bar)
import React, { useState, useEffect, useRef } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "./lib/authContext";
import { SUBSCRIPTIONS_ENABLED } from "./shared/config/env";
import { FREE_FEATURES, PRO_FEATURES } from "./shared/billing/planCatalog";
import useProPlans from "./shared/billing/useProPlans";
import { yearlySavingsFromPlans } from "./shared/billing/yearlySavings";
import { TRIAL_CTA } from "./shared/billing/useTrial";
import Cta from "./shared/cta/Cta";
import { ctaTarget } from "./shared/cta/returnPath";
import {
  LogoMark,
  FloatCalendar, FloatBook, FloatClock,
  IconScan, IconCalendarFlip, IconClockSweep, IconChat,
  VerdictIcon,
  MiniBook, MiniPencil, MiniPaper, MiniBulb,
  SceneCommunity, SceneGroup, ScenePartner, SceneMentor, SceneResources, SceneShop,
  TrustFilterScene, ShieldCheck, ShieldQuestion,
} from "./landingart";
import usePublicPageHead from "./shared/seo/publicPageHead";
import "./landing.css";
import { track } from "./lib/track";

// For `/app/*` deep links, send guests through signup with a `next` param so
// the CTA never dead-ends on a protected route; authed users go straight in.
function guestSafe(path, isAuthed) {
  if (isAuthed) return path;
  if (typeof path !== "string" || !path.startsWith("/app/")) return path;
  return `/signup?next=${encodeURIComponent(path)}`;
}

const prefersReduced = () => typeof window !== "undefined" && window.matchMedia
  && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

// ---- Helpers ----
function useReveal() {
  const ref = useRef(null);
  const [seen, setSeen] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (prefersReduced() || typeof IntersectionObserver === "undefined") { setSeen(true); return; }
    const io = new IntersectionObserver((entries) => {
      entries.forEach(e => { if (e.isIntersecting) { setSeen(true); io.disconnect(); } });
    }, { threshold: 0.18 });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  return [ref, seen];
}

function useScrolled(threshold = 40) {
  const [s, setS] = useState(false);
  useEffect(() => {
    const onScroll = () => setS(window.scrollY > threshold);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, [threshold]);
  return s;
}

function rippleHandler(e) {
  if (prefersReduced()) return;
  const btn = e.currentTarget;
  const rect = btn.getBoundingClientRect();
  const r = document.createElement("span");
  r.className = "ripple";
  const size = Math.max(rect.width, rect.height);
  r.style.width = r.style.height = size + "px";
  r.style.left = (e.clientX - rect.left - size / 2) + "px";
  r.style.top  = (e.clientY - rect.top  - size / 2) + "px";
  btn.appendChild(r);
  setTimeout(() => r.remove(), 700);
}

function burstConfetti(originX, originY) {
  if (prefersReduced()) return;
  const colors = ["#E47A5A", "#5DA877", "#E0A640", "#6E9DD0", "#B3577A", "#2F7E7E"];
  const canvas = document.createElement("canvas");
  canvas.className = "confetti-canvas";
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;
  document.body.appendChild(canvas);
  const ctx = canvas.getContext("2d");
  const pieces = Array.from({ length: 60 }, () => ({
    x: originX, y: originY,
    vx: (Math.random() - 0.5) * 9,
    vy: -Math.random() * 9 - 3,
    g: 0.35,
    size: 4 + Math.random() * 4,
    color: colors[Math.floor(Math.random() * colors.length)],
    rot: Math.random() * Math.PI,
    vr: (Math.random() - 0.5) * 0.3,
    life: 60 + Math.random() * 30,
  }));
  let frame = 0;
  function tick() {
    frame++;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    let alive = false;
    pieces.forEach(p => {
      if (p.life <= 0) return;
      alive = true;
      p.x += p.vx; p.y += p.vy; p.vy += p.g; p.rot += p.vr; p.life--;
      ctx.save();
      ctx.translate(p.x, p.y); ctx.rotate(p.rot);
      ctx.fillStyle = p.color;
      ctx.fillRect(-p.size / 2, -p.size / 2, p.size, p.size * 0.6);
      ctx.restore();
    });
    if (alive && frame < 120) requestAnimationFrame(tick);
    else canvas.remove();
  }
  requestAnimationFrame(tick);
}

function Counter({ to, duration = 1100, suffix = "", trigger }) {
  const [val, setVal] = useState(0);
  useEffect(() => {
    if (!trigger) return;
    if (prefersReduced()) { setVal(to); return; }
    const start = performance.now();
    const tick = (t) => {
      const p = Math.min(1, (t - start) / duration);
      const eased = 1 - Math.pow(1 - p, 3);
      setVal(Math.round(to * eased));
      if (p < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }, [to, duration, trigger]);
  return <span>{val}{suffix}</span>;
}

// ---- Top nav ----
function Nav() {
  const scrolled = useScrolled(40);
  const auth = useAuth();
  const navigate = useNavigate();
  const startTarget = auth.isAuthed ? "/app" : "/signup";
  return (
    <nav className={"nav " + (scrolled ? "scrolled" : "")}>
      <div className="container nav-inner">
        <a href="#top" className="nav-logo">
          <LogoMark size={30} />
          <span>Career Copilot</span>
        </a>
        <div className="nav-links">
          <a href="#how">How it helps</a>
          <a href="#exams">Exams</a>
          {SUBSCRIPTIONS_ENABLED && <a href="#pricing">Pricing</a>}
          <a href="#faq">FAQ</a>
        </div>
        <div className="nav-spacer" />
        <div className="nav-cta">
          <Link className="btn btn-ghost btn-sm" to="/login" onMouseDown={rippleHandler}>Log in</Link>
          <button className="btn btn-primary btn-sm" onMouseDown={rippleHandler} onClick={() => { track("landing_cta_clicked", { cta: "nav_start" }); navigate(startTarget); }}>
            {auth.isAuthed ? "Open my dashboard" : "Start free"}
          </button>
        </div>
      </div>
    </nav>
  );
}

// ---- Hero ----
function Hero() {
  const [mockSeenRef, mockSeen] = useReveal();
  const artRef = useRef(null);
  const auth = useAuth();
  const navigate = useNavigate();

  // Parallax on hero illustration
  useEffect(() => {
    if (prefersReduced()) return;
    const onScroll = () => {
      const el = artRef.current; if (!el) return;
      const y = window.scrollY;
      if (y > 600) return;
      el.style.transform = `translateY(${y * 0.12}px)`;
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  // Headline words fade up with stagger
  const headline = "Find the right government exams.\nKnow what to study every day.";

  return (
    <header className="hero" id="top">
      <div className="container hero-grid">
        <div>
          <span className="eyebrow"><span className="dot"></span>For Indian government exam aspirants</span>
          <h1 className="hero-h">
            {headline.split("\n").map((line, li) => (
              <span key={li} style={{ display: "block" }}>
                {line.split(" ").map((w, i) => {
                  const isUnderline = (li === 1 && w === "every");
                  return (
                    <span key={i} className={"word" + (isUnderline ? " underline" : "")}
                          style={{ animationDelay: ((li * 6 + i) * 70 + 100) + "ms" }}>
                      {w}{i < line.split(" ").length - 1 ? " " : ""}
                    </span>
                  );
                })}
              </span>
            ))}
          </h1>
          <p className="hero-sub">
            Career Copilot helps you check which exams you can apply for, track important dates,
            follow a daily study plan, and get support when stuck.
          </p>
          <div className="hero-cta">
            <button className="btn btn-primary" onMouseDown={rippleHandler}
              onClick={(e) => {
                const r = e.currentTarget.getBoundingClientRect();
                burstConfetti(r.left + r.width / 2, r.top + r.height / 2);
                track("landing_cta_clicked", { cta: "hero_eligibility" });
                navigate(guestSafe("/app/eligibility", auth.isAuthed));
              }}>
              Check my eligibility <span className="arrow">→</span>
            </button>
            <button className="btn btn-secondary" onMouseDown={rippleHandler}
              onClick={() => { track("landing_cta_clicked", { cta: "hero_study_plan" }); navigate(guestSafe("/app/study/plan", auth.isAuthed)); }}>
              Start my study plan
            </button>
          </div>
          {SUBSCRIPTIONS_ENABLED ? (
            <div className="hero-trial">
              <Cta surface="landing" variant="link" to={ctaTarget("/app/pricing", auth.isAuthed)} testId="hero-trial-link">
                Try Pro free for 1 month — no payment needed
              </Cta>
            </div>
          ) : null}
          <div className="hero-meta">
            <span className="check">✓</span> Free to start. No credit card needed.
          </div>
        </div>

        <div className="hero-art" ref={artRef}>
          <div className="float float-1"><FloatCalendar /></div>
          <div className="float float-2"><FloatBook /></div>
          <div className="float float-3"><FloatClock /></div>

          <div className="mock" ref={mockSeenRef}>
            <div className="mock-dots"><i></i><i></i><i></i></div>
            <div className="mock-title">Your week at a glance</div>
            <div className="mock-cards">
              <div className="mcard">
                <div className="label">ELIGIBLE EXAMS</div>
                <div className="count"><Counter to={4} trigger={mockSeen} /></div>
                <div className="sub">SSC CGL, CHSL, RRB NTPC, Banking</div>
                <div className="corner">
                  <svg width="22" height="22" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10" fill="#5DA877" /><path d="M7 12 l3 3 l7 -7" stroke="#fff" strokeWidth="2.4" fill="none" strokeLinecap="round" strokeLinejoin="round" /></svg>
                </div>
              </div>
              <div className="mcard">
                <div className="label">UPCOMING DEADLINES</div>
                <div className="count"><Counter to={7} trigger={mockSeen} /></div>
                <div className="sub">Next: 28 May · Application close</div>
                <div className="corner">
                  <svg width="22" height="22" viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="16" rx="3" fill="#E0A640" /><rect x="3" y="5" width="18" height="5" rx="3" fill="#B58859" /></svg>
                </div>
              </div>
              <div className="mcard col2 plan">
                <div>
                  <div className="label">TODAY'S STUDY PLAN</div>
                  <div className="count" style={{ fontSize: 22, marginTop: 8 }}>
                    On track <span style={{ color: "#5DA877" }}>✓</span>
                  </div>
                  <div className="sub">3 of 4 sessions complete</div>
                </div>
                <div className="ticks">
                  <span className="tick done"></span>
                  <span className="tick done"></span>
                  <span className="tick done"></span>
                  <span className="tick"></span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </header>
  );
}

// ---- How it helps ----
function HowItHelps() {
  const [ref, seen] = useReveal();
  const items = [
    { icon: <IconScan />, title: "Check eligibility", text: "Tell us your education, age, category, and state. We show exams you may apply for." },
    { icon: <IconCalendarFlip />, title: "Track deadlines", text: "Application dates, admit cards, results, documents, and reminders — all in one place." },
    { icon: <IconClockSweep />, title: "Study daily", text: "A clear daily plan based on your exam, available time, weak areas, and exam date." },
    { icon: <IconChat />, title: "Get support", text: "Ask doubts, join study groups, find a partner, use free resources, talk to a mentor." },
  ];
  return (
    <section className="section" id="how" ref={ref}>
      <div className="container">
        <div className={"reveal " + (seen ? "in" : "")}>
          <span className="kicker">How it helps</span>
          <h2 className="h">Four simple things you can do today.</h2>
          <p className="h-sub">No big lectures. No course bundles. Just the help you actually need to move forward.</p>
        </div>
        <div className="how-grid">
          {items.map((it, i) => (
            <div key={i} className={"how-card reveal " + (seen ? "in" : "")} style={{ transitionDelay: (i * 80 + 100) + "ms" }}>
              <div className="icon-wrap">{it.icon}</div>
              <h3>{it.title}</h3>
              <p>{it.text}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

// ---- Eligibility demo ----
function EligibilityDemo() {
  const [ref, seen] = useReveal();
  const cards = [
    { cls: "green", verdict: "You can apply", name: "SSC CGL", reason: "Your education, age, and category match this exam's requirements.", kind: "green" },
    { cls: "amber", verdict: "More information needed", name: "RBI Grade B", reason: "Please add your work experience and degree subject to confirm.", kind: "amber" },
    { cls: "red",   verdict: "You may not qualify", name: "State PSC", reason: "This exam requires domicile of a specific state. You can switch to another state's PSC.", kind: "red" },
  ];
  return (
    <section className="section" ref={ref} style={{ background: "linear-gradient(180deg, var(--cream) 0%, var(--cream-2) 100%)" }}>
      <div className="container">
        <div className={"reveal " + (seen ? "in" : "")}>
          <span className="kicker">See where you stand</span>
          <h2 className="h">Know where you stand before filling forms.</h2>
          <p className="h-sub">Answer a few short questions and we tell you, plainly, which exams are open to you and why.</p>
        </div>
        <div className="elig-cards">
          {cards.map((c, i) => (
            <div key={i} className={"elig-card " + c.cls + (seen ? " in" : "")}>
              <VerdictIcon kind={c.kind} />
              <div className="badge">
                {c.cls === "green" && <span>✓</span>}
                {c.cls === "amber" && <span>◐</span>}
                {c.cls === "red"   && <span>✕</span>}
                {c.verdict}
              </div>
              <div className="name">{c.name}</div>
              <div className="reason">{c.reason}</div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

// ---- Daily plan timeline ----
function DailyPlan() {
  const [ref, seen] = useReveal();
  const slots = [
    { time: "7:00 AM",  title: "Revise Polity",         tag: "30 min · book chapter 4",    art: <MiniBook />,   state: "done" },
    { time: "10:00 AM", title: "Practice Quant",        tag: "20 questions · time-trial",   art: <MiniPencil />, state: "done" },
    { time: "6:00 PM",  title: "Review mock mistakes",  tag: "Last weekend's mock",         art: <MiniPaper />,  state: "now" },
    { time: "9:00 PM",  title: "Quick revision",        tag: "Today's notes · 15 min",      art: <MiniBulb />,   state: "" },
  ];
  return (
    <section className="section" ref={ref}>
      <div className="container">
        <div className={"reveal " + (seen ? "in" : "")}>
          <span className="kicker">Today's plan</span>
          <h2 className="h">A clear plan for today.</h2>
          <p className="h-sub">Short blocks, one thing at a time. You always know what's next.</p>
        </div>
        <div className={"tl-wrap " + (seen ? "in" : "")} style={{ maxWidth: 640 }}>
          <div className="tl-line"></div>
          {slots.map((s, i) => (
            <div key={i} className={"tl-row " + s.state}>
              <div className="time">{s.time}</div>
              <div className="tl-dot"></div>
              <div className="tl-card">
                <div className="mini-ill">{s.art}</div>
                <div>
                  <div className="ttitle">{s.title}</div>
                  <div className="ttag">{s.tag}</div>
                </div>
                <div className="check-mark">{s.state === "done" ? "✓" : ""}</div>
              </div>
            </div>
          ))}
          <div className="tl-note">
            <svg width="20" height="20" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10" fill="#E0A640" /><path d="M12 7 v6 M12 16 v1" stroke="#fff" strokeWidth="2.4" strokeLinecap="round" /></svg>
            <span>Plans change when your exam date, progress, or available time changes.</span>
          </div>
        </div>
      </div>
    </section>
  );
}

// ---- Support grid ----
function Support() {
  const [ref, seen] = useReveal();
  const items = [
    { scene: <SceneCommunity />,  title: "Community",            text: "Ask doubts and discuss exam preparation." },
    { scene: <SceneGroup />,      title: "Study Groups",         text: "Join small groups preparing for similar exams." },
    { scene: <ScenePartner />,    title: "Accountability Partner", text: "Pair with another aspirant and check in regularly." },
    { scene: <SceneMentor />,     title: "Mentors",              text: "Get guidance from experienced mentors." },
    { scene: <SceneResources />,  title: "Free Resources",       text: "Use notes, links, official PDFs, and study material." },
    { scene: <SceneShop />,       title: "Marketplace",          text: "Buy extra courses or notes only when you need them." },
  ];
  return (
    <section className="section" ref={ref} style={{ background: "var(--cream-2)" }}>
      <div className="container">
        <div className={"reveal " + (seen ? "in" : "")}>
          <span className="kicker">You are not alone</span>
          <h2 className="h">Prepare with people, not alone.</h2>
          <p className="h-sub">Friends to share doubts with, a partner to keep you accountable, and mentors when you need guidance.</p>
        </div>
        <div className="support-grid">
          {items.map((it, i) => (
            <div key={i} className={"s-card reveal " + (seen ? "in" : "")} style={{ transitionDelay: (i * 60 + 80) + "ms" }}>
              <div className="scene-wrap">{it.scene}</div>
              <div>
                <h3>{it.title}</h3>
                <p>{it.text}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

// ---- Trust ----
function Trust() {
  const [ref, seen] = useReveal();
  return (
    <section className="section" ref={ref}>
      <div className="container">
        <div className={"reveal " + (seen ? "in" : "")}>
          <span className="kicker">What you can trust</span>
          <h2 className="h">We separate official updates from rumours.</h2>
          <p className="h-sub">Official notices change your deadlines and plan. Anything we cannot confirm is shown separately and clearly.</p>
        </div>
        <div className="trust-wrap">
          <div className={"trust-illus reveal " + (seen ? "in" : "")}><TrustFilterScene /></div>
          <div className="trust-cards">
            <div className={"tcard official reveal " + (seen ? "in" : "")}>
              <ShieldCheck />
              <div className="glab">Green badge</div>
              <h3>Official update</h3>
              <p style={{ margin: 0, color: "var(--ink-2)" }}>Can update your deadlines and plan.</p>
            </div>
            <div className={"tcard unconf reveal " + (seen ? "in" : "")} style={{ transitionDelay: "120ms" }}>
              <ShieldQuestion />
              <div className="glab">Amber badge</div>
              <h3>Unconfirmed update</h3>
              <p style={{ margin: 0, color: "var(--ink-2)" }}>Shown separately until confirmed.</p>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

// ---- Exams covered ----
function Exams() {
  const [ref, seen] = useReveal();
  const pills = [
    { n: "UPSC",      tag: "solid",    count: "12 upcoming dates" },
    { n: "SSC",       tag: "solid",    count: "9 upcoming dates" },
    { n: "Banking",   tag: "solid",    count: "14 upcoming dates" },
    { n: "Railways",  tag: "solid",    count: "6 upcoming dates" },
    { n: "Defence",   tag: "solid",    count: "5 upcoming dates" },
    { n: "State PSC", tag: "outlined", count: "Limited support" },
    { n: "PSU",       tag: "outlined", count: "Limited support" },
  ];
  return (
    <section className="section" id="exams" ref={ref} style={{ background: "var(--cream-2)" }}>
      <div className="container">
        <div className={"reveal " + (seen ? "in" : "")}>
          <span className="kicker">Exams we cover</span>
          <h2 className="h">Prepare for exams like:</h2>
        </div>
        <div className="exam-pills">
          {pills.map((p, i) => (
            <span key={i} className={"epill " + p.tag + (seen ? " in" : "")} style={{ animationDelay: (i * 50 + 100) + "ms" }}>
              {p.tag === "outlined" && <span className="dot" />}
              {p.n}
              <span className="tip">{p.count}</span>
            </span>
          ))}
        </div>
      </div>
    </section>
  );
}

// ---- Pricing ----
// PLAN-GATE-1: Free and Pro, from the same lists as the in-app Pricing page;
// prices come from GET /api/plans.
function Pricing() {
  const [ref, seen] = useReveal();
  const auth = useAuth();
  const navigate = useNavigate();
  const { plans: proPlans } = useProPlans();
  const savings = yearlySavingsFromPlans(proPlans);
  const cards = [
    { name: "Free", prices: [{ amt: "₹0", per: "" }], bullets: FREE_FEATURES,
      cta: "Start free", to: auth.isAuthed ? "/app" : "/signup" },
    { name: "Pro", prices: proPlans.map((p) => ({ amt: p.price, per: "for " + p.term,
        savings: p.code === "pro_annual" ? savings : null })), bullets: PRO_FEATURES,
      note: "1-month free trial",
      cta: TRIAL_CTA, featured: true, to: ctaTarget("/app/pricing", auth.isAuthed),
      more: { label: "See Pro plans", to: ctaTarget("/app/pricing", auth.isAuthed) } },
  ];
  return (
    <section className="section" id="pricing" ref={ref}>
      <div className="container">
        <div className={"reveal " + (seen ? "in" : "")}>
          <span className="kicker">Pricing</span>
          <h2 className="h">Start free. Go Pro when you want no limits.</h2>
          <p className="h-sub">Finding your exams and starting to prepare is free. Pro removes the daily and monthly limits. One-time payment, no auto-renewal.</p>
        </div>
        <div className="price-grid price-grid-two">
          {cards.map((p, i) => (
            <div key={p.name} className={"pcard " + (p.featured ? "featured " : "") + "reveal " + (seen ? "in" : "")}
                 style={{ transitionDelay: (i * 100 + 100) + "ms" }} data-testid={"landing-plan-" + p.name.toLowerCase()}>
              <div className="pname">{p.name}</div>
              {p.prices.map((pr) => (
                <React.Fragment key={pr.amt + pr.per}>
                  <div className="ppr">
                    {pr.savings ? <s className="per" data-testid="landing-yearly-full">{pr.savings.fullPrice}</s> : null}
                    <span className="amt">{pr.amt}</span><span className="per">{pr.per}</span>
                  </div>
                  {pr.savings ? (
                    <div className="psave">
                      <span className="psave-badge" data-testid="landing-yearly-badge">{pr.savings.badge}</span>
                      <span className="per" data-testid="landing-yearly-per-month">{pr.savings.perMonth}</span>
                    </div>
                  ) : null}
                </React.Fragment>
              ))}
              {p.note ? <div className="pnote" data-testid="landing-plan-trial">{p.note}</div> : null}
              <ul>{p.bullets.map((b) => <li key={b}>{b}</li>)}</ul>
              <div className="pcta">
                <button className={"btn " + (p.featured ? "btn-primary" : "btn-secondary")} style={{ width: "100%" }}
                  onMouseDown={rippleHandler} onClick={() => navigate(p.to)}
                  data-testid={"landing-plan-" + p.name.toLowerCase() + "-cta"}>{p.cta}</button>
                {p.more ? (
                  <div className="pmore">
                    <Cta surface="landing" variant="link" to={p.more.to} testId="landing-plan-pro-more">{p.more.label}</Cta>
                  </div>
                ) : null}
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

// ---- FAQ ----
function FAQ() {
  const [ref, seen] = useReveal();
  const items = [
    { q: "I just graduated. Where should I start?",
      a: "Tell us your degree, age, and state. We will show the exams you can apply for right now, with their next dates. From there, you can start a study plan in one tap." },
    { q: "Can I find exams based on my qualification?",
      a: "Yes. We match exams to your education, age, category, and state. You will see what fits — and what you can prepare for later." },
    { q: "Will this remind me about forms and dates?",
      a: "Yes. We track application start, application close, admit card, exam day, and result. You get a reminder before each one." },
    { q: "Can I use it for SSC, Banking, UPSC, or State PSC?",
      a: "Yes for SSC, Banking, UPSC, Railways, and Defence — fully supported. State PSC has limited support today and is expanding." },
    { q: "Is it free?",
      // PLAN-GATE-1: with subscriptions off, nothing on the app can be bought.
      a: SUBSCRIPTIONS_ENABLED
        ? "Yes, the Free plan stays free: eligibility checks, deadline tracking, a study plan for one exam, notes, revision and community, plus 20 practice questions a day and 2 full mocks a month. Pro removes those limits and adds the adaptive mock. It is a one-time payment and does not renew by itself."
        : "Yes. Eligibility checks, deadline tracking, daily study plans, community, and free resources are all free to use." },
    { q: "Do I need a mentor?",
      a: "No. Most aspirants do well with the daily plan and community. A mentor helps if you are stuck, switching exams, or in your final 60 days." },
  ];
  return (
    <section className="section" id="faq" ref={ref}>
      <div className="container">
        <div className={"reveal " + (seen ? "in" : "")}>
          <span className="kicker">Common questions</span>
          <h2 className="h">Questions aspirants ask us.</h2>
        </div>
        <div className={"faq reveal " + (seen ? "in" : "")}>
          {items.map((it, i) => (
            <details key={i} className="fitem">
              <summary><span className="plus"></span>{it.q}</summary>
              <div className="fans">{it.a}</div>
            </details>
          ))}
        </div>
      </div>
    </section>
  );
}

// ---- Teach or sell (CTA-1) ----
// LIST-1 listings are admin-curated and money goes straight to the seller,
// so this shows whatever the payments and subscriptions flags are.
function TeachOrSell() {
  return (
    <section className="section" id="teach" data-testid="landing-sell">
      <div className="container">
        <div className="band">
          <div>
            <span className="kicker">For mentors, note-makers and coaching institutes</span>
            <h2 className="h">Teach or sell on Career Copilot</h2>
            <p className="h-sub">
              List your notes, mentor lectures or courses. We review every listing, buyers pay you directly,
              and there is no listing fee for now.
            </p>
          </div>
          <div className="band-cta">
            <Cta surface="landing" to="/sell?type=mentor_lecture" testId="landing-sell-mentor">Become a mentor</Cta>
            <Cta surface="landing" variant="secondary" to="/sell?type=notes" testId="landing-sell-notes">
              List your notes or course
            </Cta>
          </div>
        </div>
      </div>
    </section>
  );
}

// ---- Final call to action (CTA-1) ----
function FinalCta() {
  const auth = useAuth();
  return (
    <section className="section" data-testid="landing-final-cta">
      <div className="container">
        <div className="band band-final">
          <div>
            <h2 className="h">See which exams you can apply for today.</h2>
            <p className="h-sub">Free to start. No credit card needed.</p>
          </div>
          <div className="band-cta">
            <Cta surface="landing" to={guestSafe("/app/eligibility", auth.isAuthed)} testId="landing-final-eligibility">
              Check my eligibility <span className="arrow">→</span>
            </Cta>
            <Cta surface="landing" variant="secondary" to={auth.isAuthed ? "/app" : "/signup"} testId="landing-final-start">
              {auth.isAuthed ? "Open my dashboard" : "Start free"}
            </Cta>
          </div>
        </div>
      </div>
    </section>
  );
}

// ---- Mobile "Start free" bar (CTA-1) ----
// Phones only (landing.css). Appears once the hero has scrolled out of view,
// steps aside while the footer is on screen, and never shows to a signed-in
// visitor. Without IntersectionObserver it stays hidden.
function MobileStartBar() {
  const auth = useAuth();
  const [heroOut, setHeroOut] = useState(false);
  const [footerIn, setFooterIn] = useState(false);
  useEffect(() => {
    if (auth.isAuthed || typeof IntersectionObserver === "undefined") return undefined;
    const hero = document.getElementById("top");
    const footer = document.querySelector(".cc-landing footer");
    const io = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        if (e.target === hero) setHeroOut(!e.isIntersecting);
        if (e.target === footer) setFooterIn(e.isIntersecting);
      });
    });
    if (hero) io.observe(hero);
    if (footer) io.observe(footer);
    return () => io.disconnect();
  }, [auth.isAuthed]);
  if (auth.isAuthed || !heroOut || footerIn) return null;
  return (
    <div className="sticky-start" data-testid="landing-sticky-start">
      <Cta surface="landing" to="/signup" testId="landing-sticky-start-cta">Start free</Cta>
    </div>
  );
}

// ---- Footer ----
function Footer() {
  return (
    <footer>
      <div className="container foot-row">
        <div className="nav-logo">
          <LogoMark size={26} />
          <span style={{ fontWeight: 700 }}>Career Copilot</span>
        </div>
        <div className="nav-spacer" />
        <div className="foot-links">
          <Link to="/privacy" data-testid="footer-privacy">Privacy</Link>
          <Link to="/terms" data-testid="footer-terms">Terms</Link>
          <Link to="/refund-policy" data-testid="footer-refund">Refund Policy</Link>
          <Link to="/contact" data-testid="footer-contact">Contact</Link>
          <Link to="/sell" data-testid="footer-sell">Sell on Career Copilot</Link>
        </div>
        <div style={{ width: "100%", textAlign: "center", paddingTop: 14, color: "var(--ink-4)", fontSize: 13 }}>
          © 2026 Career Copilot. Made for aspirants in India.
        </div>
      </div>
    </footer>
  );
}

// ---- Page ----
export default function Landing() {
  usePublicPageHead("/");
  return (
    <div className="cc-landing">
      <Nav />
      <Hero />
      <HowItHelps />
      <EligibilityDemo />
      <DailyPlan />
      <Support />
      <Trust />
      <Exams />
      {SUBSCRIPTIONS_ENABLED && <Pricing />}
      <FAQ />
      <TeachOrSell />
      <FinalCta />
      <Footer />
      <MobileStartBar />
    </div>
  );
}
