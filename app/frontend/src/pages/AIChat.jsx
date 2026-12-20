import React, { useEffect, useRef, useState } from "react";
import { Bot, Send, Sparkles } from "lucide-react";
import { api } from "../lib/api";
import useSubscription from "../shared/billing/useSubscription";
import UsageHint, { usageText } from "../shared/billing/UsageHint";

// AI-1: the server marks a reply it could not get from the model.
const LIMITED_MODEL = "scripted-v1";
export const AI_NOTICE = "AI answers can be wrong — check the official notification before you act.";

const replyOf = (r) => (typeof r === "string"
  ? { reply: r, limited: false }
  : { reply: typeof r?.content === "string" ? r.content : "", limited: r?.model === LIMITED_MODEL });

// History arrives as one row per message; the thread shows question + answer.
export function toTurns(items) {
  const turns = [];
  (Array.isArray(items) ? items : []).forEach((row) => {
    const content = typeof row?.content === "string" ? row.content : "";
    if (row?.role === "assistant") {
      const last = turns[turns.length - 1];
      if (last && !last.reply) Object.assign(last, replyOf(row));
      else turns.push({ message: "", ...replyOf(row) });
    } else if (row?.role === "user") {
      turns.push({ message: content, reply: "" });
    } else if (typeof row?.message === "string") {
      turns.push({ message: row.message, ...replyOf(row.reply ?? "") });
    }
  });
  return turns.filter((t) => t.message || t.reply);
}

export default function AIChat() {
  const [guidance, setGuidance] = useState(null);
  const [messages, setMessages] = useState([]);
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const endRef = useRef(null);
  const { data: subscription, refresh: refreshQuota, isPro } = useSubscription();
  // CTA-1: "3 of 5 free AI messages used today · Get Pro for more messages".
  const aiHint = usageText(subscription?.usage, "ai_msg", "AI messages", "today", isPro);

  useEffect(() => {
    api.get("/api/ai/guidance").then(setGuidance).catch(() => {});
    api.get("/api/ai/history").then((d) => setMessages(toTurns(d?.items))).catch((e) => { if (process.env.NODE_ENV !== "production") console.error(e); });
  }, []);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length]);

  async function send(msg, promptId) {
    const body = msg ?? text;
    if (!body?.trim()) return;
    setSending(true);
    setText("");
    setMessages((m) => [...m, { message: body, reply: "", pending: true }]);
    try {
      const r = await api.post("/api/ai/chat", { message: body, prompt_id: promptId });
      setMessages((m) => {
        const next = [...m];
        next[next.length - 1] = { message: body, ...replyOf(r?.reply) };
        return next;
      });
    } catch (e) {
      // PLAN-GATE-1: a refused message was not sent — take it back out of the
      // thread instead of leaving it "thinking…". The upgrade prompt explains.
      if (e?.status === 402) {
        setMessages((m) => m.slice(0, -1));
        setText(body);
        return;
      }
      throw e;
    } finally {
      setSending(false);
      refreshQuota();
    }
  }

  return (
    <div className="grid lg:grid-cols-4 gap-4 h-[calc(100vh-7rem)]" data-testid="ai-chat-page">
      <aside className="soft-card rounded-2xl p-4 space-y-4">
        <div>
          <div className="text-[11px] uppercase tracking-widest text-muted-foreground">Copilot AI</div>
          <div className="font-heading text-lg font-semibold mt-1">{guidance?.greeting || "Hey, ready when you are."}</div>
          <div className="text-xs text-muted-foreground mt-2">{guidance?.note}</div>
        </div>
        <div>
          <div className="text-[11px] uppercase tracking-widest text-muted-foreground mb-2">Quick prompts</div>
          <div className="space-y-1.5">
            {(guidance?.prompts || []).map((p) => (
              <button
                key={p.id}
                onClick={() => send(p.title, p.id)}
                data-testid={`ai-prompt-${p.id}`}
                className="w-full text-left text-sm px-3 py-2 rounded-lg hover:bg-clay-50 border border-transparent hover:border-clay-200"
              >
                {p.title}
              </button>
            ))}
          </div>
        </div>
      </aside>

      <div className="lg:col-span-3 flex flex-col soft-card rounded-2xl">
        <div className="flex items-center gap-3 p-4 border-b border-border">
          <div className="h-8 w-8 rounded-full bg-dusk-800 text-white grid place-items-center"><Bot className="h-4 w-4" /></div>
          <div>
            <div className="font-heading font-semibold">Copilot AI</div>
            <div className="text-[11px] text-muted-foreground">Explanatory only · does not override official data</div>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.length === 0 && (
            <div className="max-w-md mx-auto text-center py-12 text-muted-foreground">
              <Sparkles className="h-5 w-5 text-clay-500 mx-auto" />
              <div className="mt-3 font-heading text-lg font-semibold">Ask anything about your prep.</div>
              <div className="text-sm">Try one of the quick prompts on the left.</div>
            </div>
          )}
          {messages.map((m, i) => (
            <div key={i}>
              {m.message ? (
                <div className="flex justify-end">
                  <div className="max-w-lg bg-clay-500 text-white rounded-2xl rounded-tr-sm px-4 py-3 text-sm">{String(m.message)}</div>
                </div>
              ) : null}
              {m.reply ? (
                <div className="flex justify-start mt-2">
                  <div className="max-w-2xl bg-clay-50 border border-clay-100 text-foreground rounded-2xl rounded-tl-sm px-4 py-3 text-sm whitespace-pre-wrap" data-testid="ai-reply">
                    {m.limited ? (
                      <span className="block mb-1 text-[11px] uppercase tracking-widest text-muted-foreground" data-testid="ai-limited-tag">Limited mode</span>
                    ) : null}
                    {String(m.reply)}
                  </div>
                </div>
              ) : null}
              {m.pending ? (
                <div className="flex justify-start mt-2">
                  <div className="bg-clay-50 rounded-2xl px-4 py-3 text-sm text-muted-foreground">thinking…</div>
                </div>
              ) : null}
            </div>
          ))}
          <div ref={endRef} />
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            send();
          }}
          className={aiHint ? "p-4 border-t border-border flex flex-wrap gap-2" : "p-4 border-t border-border flex gap-2"}
          data-testid="ai-form"
        >
          {aiHint ? (
            <div className="w-full text-xs text-muted-foreground" data-testid="ai-quota-hint">
              <UsageHint text={aiHint} cta="Get Pro for more messages" />
            </div>
          ) : null}
          <input
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Ask about your plan, your eligibility, your next step…"
            className="flex-1 px-4 py-2.5 rounded-full bg-white/80 border border-border text-sm"
            data-testid="ai-input"
          />
          <button disabled={sending} className="btn btn-primary" data-testid="ai-send">
            <Send className="h-4 w-4" /> Send
          </button>
        </form>
        <p className="px-4 pb-3 -mt-1 text-xs text-muted-foreground" data-testid="ai-notice">{AI_NOTICE}</p>
      </div>
    </div>
  );
}
