import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { useAuth, SignInButton, UserButton } from "@clerk/clerk-react";
import { ArrowUp, AudioLines, Brain, Menu, Plus, ShieldCheck, Sparkles, Trash2, X } from "lucide-react";
import LocalWorkspace from "./LocalWorkspace";
import GuardianPanel from "./GuardianPanel";

const API = import.meta.env.VITE_NOVA_API_URL || "http://localhost:8000/api/v1";

type Message = { id?: string; role: "user" | "assistant"; content: string };
type Conversation = { id: string; title: string; created_at: string };
type MemoryItem = { id: string; content: string; category: string; created_at: string };

function Workspace() {
  const auth = useAuth();
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [memories, setMemories] = useState<MemoryItem[]>([]);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [memoryDraft, setMemoryDraft] = useState("");
  const [memoryCategory, setMemoryCategory] = useState("general");
  const [busy, setBusy] = useState(false);
  const [planning, setPlanning] = useState(false);
  const [notice, setNotice] = useState("");
  const [menuOpen, setMenuOpen] = useState(false);
  const [view, setView] = useState<"chat" | "memory" | "guardian">("chat");

  async function request(path: string, init: RequestInit = {}) {
    const token = await auth.getToken();
    if (!token) throw new Error("Please sign in to use NOVA.");
    const response = await fetch(`${API}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}`, ...init.headers },
    });
    if (!response.ok) {
      const payload = await response.json().catch(() => ({}));
      throw new Error(payload.detail || `NOVA API error (${response.status})`);
    }
    if (response.status === 204) return null;
    return response.json();
  }

  async function loadConversations() {
    try { setConversations(await request("/conversations")); }
    catch (error) { setNotice(error instanceof Error ? error.message : "Could not load conversations."); }
  }

  async function loadMemories() {
    try { setMemories(await request("/memories")); }
    catch (error) { setNotice(error instanceof Error ? error.message : "Could not load memory."); }
  }

  useEffect(() => {
    if (auth.isSignedIn) {
      void loadConversations();
      void loadMemories();
    }
  }, [auth.isSignedIn]);

  async function openConversation(id: string) {
    try {
      const data = await request(`/conversations/${id}`);
      setConversationId(id);
      setMessages(data.messages);
      setView("chat");
      setNotice("");
      setMenuOpen(false);
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Could not open conversation.");
    }
  }

  function newConversation() {
    setConversationId(null);
    setMessages([]);
    setView("chat");
    setPlanning(false);
    setNotice("");
    setMenuOpen(false);
  }

  async function saveMemory(event: FormEvent) {
    event.preventDefault();
    const content = memoryDraft.trim();
    if (!content || busy) return;
    setBusy(true);
    try {
      await request("/memories", {
        method: "POST",
        body: JSON.stringify({ content, category: memoryCategory }),
      });
      setMemoryDraft("");
      await loadMemories();
      setNotice("Memory saved to your NOVA account.");
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Could not save memory.");
    } finally { setBusy(false); }
  }

  async function deleteMemory(id: string) {
    try {
      await request(`/memories/${id}`, { method: "DELETE" });
      setMemories(current => current.filter(item => item.id !== id));
      setNotice("Memory deleted.");
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Could not delete memory.");
    }
  }

  async function sendMessage(event: FormEvent) {
    event.preventDefault();
    const text = input.trim();
    if (!text || busy) return;
    setInput("");
    setMessages(current => [...current, { role: "user", content: text }]);
    setBusy(true);
    setNotice("");
    try {
      if (planning) {
        const result = await request("/tasks/plan", {
          method: "POST",
          body: JSON.stringify({ request: text }),
        });
        const plan = result.plan;
        const summary = [
          `**Plan: ${plan.goal}**`,
          plan.summary,
          ...plan.steps.map((step: { id: number; title: string; description: string; tool_name?: string | null; tool_arguments: Record<string, unknown>; requires_approval: boolean }) =>
            `${step.id}. ${step.title} — ${step.description}${step.tool_name ? ` (tool: ${step.tool_name}, arguments: ${JSON.stringify(step.tool_arguments)})` : ""}${step.requires_approval ? " [approval required]" : ""}`),
          ...(plan.user_input_needed.length ? [`Information needed: ${plan.user_input_needed.join("; ")}`] : []),
          "",
          "This is a proposal only. No actions have been executed.",
        ].join("\n");
        setMessages(current => [...current, { role: "assistant", content: summary }]);
        setPlanning(false);
      } else {
        const token = await auth.getToken();
        if (!token) throw new Error("Please sign in to use NOVA.");
        const response = await fetch(`${API}/chat/stream`, {
          method: "POST",
          headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
          body: JSON.stringify({ message: text, conversation_id: conversationId }),
        });
        if (!response.ok) {
          const payload = await response.json().catch(() => ({}));
          throw new Error(payload.detail || `NOVA API error (${response.status})`);
        }
        if (!response.body) throw new Error("This browser does not support streamed responses.");
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";
        let streamFailed = false;
        while (true) {
          const { value, done } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          const events = buffer.split(/\r?\n\r?\n/);
          buffer = events.pop() || "";
          for (const event of events) {
            const line = event.split(/\r?\n/).find(part => part.startsWith("data:"));
            if (!line) continue;
            const payload = JSON.parse(line.slice(5).trim());
            if (payload.type === "meta") {
              setConversationId(payload.conversation_id);
              setMessages(current => [...current, { role: "assistant", content: "" }]);
            } else if (payload.type === "delta") {
              setMessages(current => {
                if (!current.length || current[current.length - 1].role !== "assistant") return current;
                const last = current[current.length - 1];
                return [...current.slice(0, -1), { ...last, content: last.content + payload.text }];
              });
            } else if (payload.type === "error") {
              streamFailed = true;
              setMessages(current => {
                if (!current.length || current[current.length - 1].role !== "assistant") {
                  return [...current, { role: "assistant", content: `I couldn't respond: ${payload.detail}` }];
                }
                const last = current[current.length - 1];
                return [...current.slice(0, -1), {
                  ...last,
                  content: last.content ? `${last.content}\\n\\n[Stream interrupted: ${payload.detail}]` : `I couldn't respond: ${payload.detail}`,
                }];
              });
            }
          }
        }
        if (!streamFailed) await loadConversations();
      }
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "NOVA could not complete the request.");
    } finally { setBusy(false); }
  }

  const signedIn = Boolean(auth.isSignedIn);

  return (
    <main className="app-shell">
      <header className="topbar">
        <button className="icon-button mobile-menu" onClick={() => setMenuOpen(!menuOpen)} aria-label="Toggle menu">
          {menuOpen ? <X size={19} /> : <Menu size={19} />}
        </button>
        <button className="wordmark" onClick={newConversation}><span className="brand-dot" />NOVA</button>
        <div className="topbar-right">
          <span className="connection"><i /> {signedIn ? "SECURE SESSION" : "PREVIEW MODE"}</span>
          <UserButton afterSignOutUrl="/" />
        </div>
      </header>

      {menuOpen && <button className="scrim" onClick={() => setMenuOpen(false)} aria-label="Close menu" />}
      <aside className={`sidebar ${menuOpen ? "sidebar-open" : ""}`}>
        <button className="new-chat" onClick={newConversation}><Plus size={16} /> New conversation</button>
        <button className={`memory-nav ${view === "memory" ? "selected" : ""}`} onClick={() => { setView("memory"); setMenuOpen(false); void loadMemories(); }}>
          <Brain size={15} /> Memory <span>{memories.length}</span>
        </button>
        <button className={`memory-nav ${view === "guardian" ? "selected" : ""}`} onClick={() => { setView("guardian"); setMenuOpen(false); setNotice(""); }}>
          <ShieldCheck size={15} /> Guardian
        </button>
        <div className="side-label">RECENT</div>
        <div className="conversation-list">
          {conversations.map(item => (
            <button key={item.id} className={`conversation-link ${conversationId === item.id ? "selected" : ""}`}
              onClick={() => void openConversation(item.id)}>{item.title}</button>
          ))}
          {!conversations.length && <p className="empty-side">Your conversations will appear here.</p>}
        </div>
        <div className="sidebar-bottom"><span className="tiny-orb" /> <span>NOVA CORE 2.0</span></div>
      </aside>

      <section className="main-stage">
        {view === "guardian" ? (\n          <GuardianPanel request={request} signedIn={signedIn} />\n        ) : view === "memory" ? (
          <div className="memory-view">
            <div className="memory-heading"><div className="eyebrow"><Brain size={13} /> PERSONAL MEMORY</div><h1>What NOVA remembers.</h1><p>Only save information you want NOVA to use in future conversations.</p></div>
            <form className="memory-form" onSubmit={saveMemory}>
              <textarea value={memoryDraft} onChange={event => setMemoryDraft(event.target.value)} placeholder="Add a memory..." rows={2} maxLength={2000} />
              <div className="memory-form-bottom">
                <input value={memoryCategory} onChange={event => setMemoryCategory(event.target.value)} maxLength={80} aria-label="Memory category" />
                <button className="send-button" type="submit" disabled={!signedIn || busy || !memoryDraft.trim()}><Plus size={17} /></button>
              </div>
            </form>
            <div className="memory-list">
              {memories.map(item => (
                <article className="memory-card" key={item.id}>
                  <div><span className="memory-category">{item.category}</span><p>{item.content}</p></div>
                  <button className="delete-memory" onClick={() => void deleteMemory(item.id)} aria-label="Delete memory"><Trash2 size={15} /></button>
                </article>
              ))}
              {!memories.length && <p className="empty-memory">No saved memories yet.</p>}
            </div>
            <button className="back-chat" onClick={newConversation}>Back to NOVA</button>
          </div>
        ) : !messages.length ? (
          <div className="welcome">
            <div className="orb-wrap" aria-label="NOVA energy core">
              <div className="orb-ring ring-one" /><div className="orb-ring ring-two" /><div className="orb-ring ring-three" /><div className="orb-glow" />
              <div className="orb"><div className="orb-highlight" /></div>
            </div>
            <div className="welcome-copy">
              <div className="eyebrow"><Sparkles size={12} /> PERSONAL AI SYSTEM</div>
              <h1>Good to have you here.</h1>
              <p>I'm NOVA. What would you like to work on?</p>
            </div>
            {!signedIn && <div className="auth-note"><SignInButton mode="modal"><button className="signin-button">Sign in to begin</button></SignInButton><span>Your conversations stay linked to your account.</span></div>}
          </div>
        ) : (
          <div className="chat-scroll"><div className="chat-content">
            {messages.map((message, index) => (
              <article key={message.id || index} className={`message message-${message.role}`}>
                {message.role === "assistant" && <span className="assistant-mark"><Sparkles size={14} /></span>}
                <div className="message-body">{message.content}</div>
              </article>
            ))}
            {busy && <div className="thinking"><span /> NOVA is thinking</div>}
          </div></div>
        )}
        {notice && <div className="notice" role="status">{notice}</div>}
        {view === "chat" && <form className="composer" onSubmit={sendMessage}>
          <textarea value={input} onChange={event => setInput(event.target.value)}
            onKeyDown={event => { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); void sendMessage(event as unknown as FormEvent); } }}
            placeholder={!signedIn ? "Sign in to send a message" : planning ? "Describe a task for NOVA to plan..." : "Message NOVA..."} rows={1}
            disabled={!signedIn || busy} />
          <div className="composer-tools">
            <button className={`mode-toggle ${planning ? "mode-active" : ""}`} type="button" onClick={() => setPlanning(!planning)} disabled={!signedIn || busy}>
              {planning ? "Planning mode" : "Plan a task"}
            </button>
            <span className="composer-hint"><AudioLines size={14} /> Voice coming later</span>
            <button className="send-button" type="submit" disabled={!signedIn || busy || !input.trim()} aria-label={planning ? "Create task plan" : "Send message"}><ArrowUp size={18} /></button>
          </div>
        </form>}
        <p className="footnote">NOVA can make mistakes. Check important information.</p>
      </section>
    </main>
  );
}

function Preview() {
  return (
    <main className="app-shell preview-shell">
      <header className="topbar"><span className="wordmark"><span className="brand-dot" />NOVA</span><span className="connection"><i /> PREVIEW</span></header>
      <section className="main-stage">
        <div className="welcome">
          <div className="orb-wrap"><div className="orb-ring ring-one" /><div className="orb-ring ring-two" /><div className="orb-ring ring-three" /><div className="orb-glow" /><div className="orb"><div className="orb-highlight" /></div></div>
          <div className="welcome-copy"><div className="eyebrow"><Sparkles size={12} /> PERSONAL AI SYSTEM</div><h1>NOVA is taking shape.</h1><p>Connect authentication to bring your assistant online.</p></div>
          <div className="auth-note">Add your Clerk publishable key and API URL to the environment file to enable your private workspace.</div>
        </div>
      </section>
    </main>
  );
}

export default function App({ authConfigured }: { authConfigured: boolean }) {
  return authConfigured ? <Workspace /> : <LocalWorkspace />;
}
