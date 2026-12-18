import { FormEvent, useEffect, useState } from "react";
import { useAuth, useUser, SignInButton, UserButton } from "@clerk/clerk-react";
import { ArrowUp, AudioLines, Menu, Plus, Sparkles, X } from "lucide-react";

const API = import.meta.env.VITE_NOVA_API_URL || "http://localhost:8000/api/v1";

type Message = { id?: string; role: "user" | "assistant"; content: string };
type Conversation = { id: string; title: string; created_at: string };

function Workspace() {
  const auth = useAuth();
  const user = useUser();
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [menuOpen, setMenuOpen] = useState(false);

  async function request(path: string, init: RequestInit = {}) {
    const token = await auth?.getToken();
    if (!token) throw new Error("Please sign in to use NOVA.");
    const response = await fetch(`${API}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}`, ...init.headers },
    });
    if (!response.ok) {
      const payload = await response.json().catch(() => ({}));
      throw new Error(payload.detail || `NOVA API error (${response.status})`);
    }
    return response.json();
  }

  async function loadConversations() {
    try { setConversations(await request("/conversations")); }
    catch (error) { setNotice(error instanceof Error ? error.message : "Could not load conversations."); }
  }

  useEffect(() => {
    if (auth?.isSignedIn) void loadConversations();
  }, [auth?.isSignedIn]);

  async function openConversation(id: string) {
    try {
      const data = await request(`/conversations/${id}`);
      setConversationId(id);
      setMessages(data.messages);
      setNotice("");
      setMenuOpen(false);
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Could not open conversation.");
    }
  }

  function newConversation() {
    setConversationId(null);
    setMessages([]);
    setNotice("");
    setMenuOpen(false);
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
      const result = await request("/chat", {
        method: "POST",
        body: JSON.stringify({ message: text, conversation_id: conversationId }),
      });
      setConversationId(result.conversation_id);
      setMessages(current => [...current, { role: "assistant", content: result.reply }]);
      await loadConversations();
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
        <div className="side-label">RECENT</div>
        <div className="conversation-list">
          {conversations.map(item => (
            <button key={item.id} className={`conversation-link ${conversationId === item.id ? "selected" : ""}`}
              onClick={() => void openConversation(item.id)}>{item.title}</button>
          ))}
          {!conversations.length && <p className="empty-side">Your conversations will appear here.</p>}
        </div>
        <div className="sidebar-bottom">
          <span className="tiny-orb" /> <span>NOVA CORE 2.0</span>
        </div>
      </aside>

      <section className="main-stage">
        {!messages.length ? (
          <div className="welcome">
            <div className="orb-wrap" aria-label="NOVA energy core">
              <div className="orb-ring ring-one" /><div className="orb-ring ring-two" />
              <div className="orb-ring ring-three" /><div className="orb-glow" />
              <div className="orb"><div className="orb-highlight" /></div>
            </div>
            <div className="welcome-copy">
              <div className="eyebrow"><Sparkles size={12} /> PERSONAL AI SYSTEM</div>
              <h1>Good to have you here.</h1>
              <p>I'm NOVA. What would you like to work on?</p>
            </div>
            {!signedIn && (
              <div className="auth-note">
                {!authConfigured
                  ? "Authentication is not configured yet. Add your Clerk publishable key to enable sign-in."
                  : <><SignInButton mode="modal"><button className="signin-button">Sign in to begin</button></SignInButton><span>Your conversations stay linked to your account.</span></>}
              </div>
            )}
          </div>
        ) : (
          <div className="chat-scroll">
            <div className="chat-content">
              {messages.map((message, index) => (
                <article key={message.id || index} className={`message message-${message.role}`}>
                  {message.role === "assistant" && <span className="assistant-mark"><Sparkles size={14} /></span>}
                  <div className="message-body">{message.content}</div>
                </article>
              ))}
              {busy && <div className="thinking"><span /> NOVA is thinking</div>}
            </div>
          </div>
        )}
        {notice && <div className="notice" role="status">{notice}</div>}
        <form className="composer" onSubmit={sendMessage}>
          <textarea value={input} onChange={event => setInput(event.target.value)}
            onKeyDown={event => { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); void sendMessage(event as unknown as FormEvent); } }}
            placeholder={signedIn ? "Message NOVA..." : "Sign in to send a message"} rows={1}
            disabled={!signedIn || busy} />
          <div className="composer-tools">
            <span className="composer-hint"><AudioLines size={14} /> Voice coming later</span>
            <button className="send-button" type="submit" disabled={!signedIn || busy || !input.trim()} aria-label="Send message">
              <ArrowUp size={18} />
            </button>
          </div>
        </form>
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
  return authConfigured ? <Workspace /> : <Preview />;
}