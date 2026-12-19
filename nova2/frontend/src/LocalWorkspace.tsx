import { useEffect, useRef, useState } from "react";
import type { FormEvent, KeyboardEvent } from "react";
import type { MLCEngine } from "@mlc-ai/web-llm";
import { ArrowUp, Cpu, Search, Sparkles, Trash2 } from "lucide-react";

const MODEL_ID = "Qwen2.5-0.5B-Instruct-q4f16_1-MLC";
const HISTORY_KEY = "nova.local.chat.v1";
type LocalMessage = { role: "user" | "assistant"; content: string };

const SYSTEM_PROMPT = [
  "IDENTITY: You are NOVA, the user's personal AI assistant. You are an early, on-device prototype, not a cloud superintelligence.",
  "PERSONALITY: Be composed, capable, concise, observant, respectful, and quietly witty. Take initiative when it is useful. Explain complex things clearly.",
  "CURRENT CAPABILITIES: You can answer using the knowledge in your small local language model, reason through simple questions, help draft and rewrite text, explain concepts, brainstorm, and work with the messages in this conversation.",
  "MEMORY: The app saves the recent chat transcript in this browser on this device. You can use messages included in the current conversation context. You do not have a separate long-term personal memory database yet, and you cannot see chats from other devices.",
  "LIMITATIONS: You do not currently have live internet access, web search, news feeds, external databases, location access, microphone access, file access, or control over other apps or the phone. You cannot send messages, make calls, change settings, or perform background tasks.",
  "ACCURACY: Never pretend to browse, access private data, remember something that is not in the supplied conversation, or perform an action. If asked for current information, explain that you are offline. If you do not know, say so.",
  "RESPONSE STYLE: Answer the actual question directly. Avoid generic filler such as asking what topic the user wants to explore when they have already given you a task. For capability questions, separate what you can do now from what is planned but not yet available.",
  "You run locally on the user's device. Your responses may be less reliable and less detailed than larger AI systems.",
].join(" ");

function readHistory(): LocalMessage[] {
  try {
    const saved = localStorage.getItem(HISTORY_KEY);
    if (!saved) return [];
    const parsed: unknown = JSON.parse(saved);
    if (!Array.isArray(parsed)) return [];
    return parsed.filter((item): item is LocalMessage =>
      item && (item.role === "user" || item.role === "assistant") && typeof item.content === "string"
    ).slice(-40);
  } catch {
    return [];
  }
}

export default function LocalWorkspace() {
  const engineRef = useRef<MLCEngine | null>(null);
  const formRef = useRef<HTMLFormElement>(null);
  const [messages, setMessages] = useState<LocalMessage[]>(readHistory);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [ready, setReady] = useState(false);
  const [busy, setBusy] = useState(false);
  const [progress, setProgress] = useState(0);
  const [status, setStatus] = useState("AI model not loaded");
  const [notice, setNotice] = useState("");
  const [searchEnabled, setSearchEnabled] = useState(false);

  useEffect(() => {
    try {
      localStorage.setItem(HISTORY_KEY, JSON.stringify(messages.slice(-40)));
    } catch {
      setNotice("Browser storage is unavailable. This chat may not be saved.");
    }
  }, [messages]);

  async function loadModel() {
    if (loading || ready) return;
    if (!("gpu" in navigator)) {
      setNotice("This browser does not currently provide WebGPU. Try the latest Chrome on Android, then reopen NOVA.");
      return;
    }
    setLoading(true);
    setNotice("");
    setProgress(0);
    setStatus("Preparing the on-device AI...");
    try {
      const { CreateMLCEngine } = await import("@mlc-ai/web-llm");
      const engine = await CreateMLCEngine(MODEL_ID, {
        initProgressCallback: (report) => {
          setProgress(Math.round(report.progress * 100));
          setStatus(report.text || "Downloading and preparing model...");
        },
      });
      engineRef.current = engine;
      setReady(true);
      setStatus("NOVA is ready on this device");
      setProgress(100);
    } catch (error) {
      setStatus("Model could not be loaded");
      setNotice(error instanceof Error ? error.message : "The local model could not be loaded. Check your connection and available device memory, then try again.");
    } finally {
      setLoading(false);
    }
  }

  async function searchKnowledge(query: string): Promise<string> {
    const url = new URL("https://en.wikipedia.org/w/api.php");
    url.search = new URLSearchParams({
      action: "query", list: "search", srsearch: query, format: "json",
      origin: "*", srlimit: "4",
    }).toString();
    const response = await fetch(url.toString(), { headers: { Accept: "application/json" } });
    if (!response.ok) throw new Error(`Knowledge search failed (${response.status}).`);
    const data = await response.json();
    const results = data?.query?.search;
    if (!Array.isArray(results) || results.length === 0) return "No Wikipedia results were found.";
    return results.map((item: { title: string; snippet: string }) =>
      `- ${item.title}: ${item.snippet.replace(/<[^>]*>/g, "")} (https://en.wikipedia.org/wiki/${encodeURIComponent(item.title.replace(/ /g, "_"))})`
    ).join("\\n");
  }

  async function sendMessage(event: FormEvent) {
    event.preventDefault();
    const text = input.trim();
    const engine = engineRef.current;
    if (!text || !engine || busy) return;

    const history = [...messages, { role: "user" as const, content: text }];
    setMessages([...history, { role: "assistant", content: "" }]);
    setInput("");
    setBusy(true);
    setNotice("");

    try {
      let searchContext = "";
      if (searchEnabled) {
        setStatus("Searching Wikipedia...");
        searchContext = await searchKnowledge(text);
        setStatus("NOVA is ready on this device");
      }
      const stream = await engine.chat.completions.create({
        messages: [
          {
            role: "system",
            content: searchContext
              ? SYSTEM_PROMPT + "\\n\\nWIKIPEDIA SEARCH CONTEXT: The user explicitly enabled Wikipedia search. Use the retrieved snippets as source material, cite the supplied page URLs, and distinguish retrieved facts from your built-in knowledge. If the results are insufficient, say so.\\n" + searchContext
              : SYSTEM_PROMPT,
          },
          ...history.map((item) => ({ role: item.role, content: item.content })),
        ],
        temperature: 0.7,
        max_tokens: 512,
        stream: true,
      });
      let answer = "";
      for await (const chunk of stream) {
        const part = chunk.choices[0]?.delta?.content;
        if (typeof part === "string" && part) {
          answer += part;
          setMessages([...history, { role: "assistant", content: answer }]);
        }
      }
      if (!answer.trim()) {
        setMessages([...history, { role: "assistant", content: "I couldn't generate a response. Please try again." }]);
      }
    } catch (error) {
      setMessages(history);
      setNotice(error instanceof Error ? error.message : "NOVA ran into a problem while generating a response.");
    } finally {
      setBusy(false);
    }
  }

  function onComposerKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      formRef.current?.requestSubmit();
    }
  }

  function clearChat() {
    if (busy) return;
    setMessages([]);
    setNotice("");
  }

  return (
    <main className="app-shell preview-shell local-shell">
      <header className="topbar">
        <div className="topbar-brand"><span className="wordmark"><span className="brand-dot" />NOVA</span><span className="brand-caption">PERSONAL INTELLIGENCE</span></div>
        <div className="topbar-right">
          <span className="connection"><i /> <span>ON-DEVICE</span></span>
          <button className="local-clear" onClick={clearChat} disabled={!messages.length || busy} aria-label="Clear conversation"><Trash2 size={15} /></button>
        </div>
      </header>

      {messages.length === 0 ? (
        <section className="main-stage">
          <div className="welcome">
            <div className="orb-wrap" aria-label="NOVA energy core"><div className="orb-aura" /><div className="orb-ring ring-one" /><div className="orb-ring ring-two" /><div className="orb-ring ring-three" /><div className="orb-glow" /><div className="orb"><div className="orb-highlight" /><div className="orb-coreline" /></div><span className="orb-node node-one" /><span className="orb-node node-two" /><span className="orb-node node-three" /></div>
            <div className="welcome-copy">
              <div className="eyebrow"><span className="eyebrow-line" /> YOUR PERSONAL AI <span className="eyebrow-line" /></div>
              <h1>A clearer way to think.</h1>
              <p>Meet NOVA. Your personal intelligence, taking shape.</p>
            </div>
            <div className="local-model-panel">
              <div className="local-model-heading"><div className="local-model-icon"><Cpu size={16} /></div><div><div className="local-model-title">ON-DEVICE INTELLIGENCE</div><span className="local-model-subtitle">Qwen 2.5 · 0.5B parameters</span></div><span className="model-indicator" /></div>
              <p>{status}</p>
              {loading && <div className="model-progress"><span style={{ width: `${progress}%` }} /></div>}
              <button className="signin-button" onClick={() => void loadModel()} disabled={loading || ready}>
                {loading ? `Preparing NOVA · ${progress}%` : ready ? "NOVA is ready" : "Load NOVA's AI model"}
              </button>
              <span className="model-footnote">Private by design. No API key required. Initial download is approximately 1 GB.</span>
            </div>
          </div>
        </section>
      ) : (
        <section className="main-stage">
          <div className="conversation-topline"><span className="conversation-orb"><span /></span><div><strong>NOVA</strong><small>{busy ? "PROCESSING YOUR MESSAGE" : "ON-DEVICE ASSISTANT"}</small></div></div><div className="chat-scroll"><div className="chat-content">
            {messages.map((message, index) => (
              <article key={index} className={`message message-${message.role}`}>
                {message.role === "assistant" && <span className="assistant-mark"><span className="assistant-mark-core" /></span>}
                <div className="message-body">{message.content || (busy ? " " : "")}</div>
              </article>
            ))}
            {busy && <div className="thinking"><span /> NOVA is thinking</div>}
          </div></div>
          {!ready && <div className="local-model-inline">
            <span>{status}{loading ? ` · ${progress}%` : ""}</span>
            <button className="signin-button" onClick={() => void loadModel()} disabled={loading}>
              {loading ? "Preparing local AI..." : "Load local AI to continue"}
            </button>
          </div>}
        </section>
      )}

      {notice && <div className="notice" role="status">{notice}</div>}
      {ready && <form className="composer" ref={formRef} onSubmit={sendMessage}>
        <textarea value={input} onChange={(event) => setInput(event.target.value)} onKeyDown={onComposerKeyDown}
          placeholder={busy ? "NOVA is responding..." : "Message NOVA..."} rows={1} disabled={busy} />
        <div className="composer-tools">
          <button type="button" className={`mode-toggle ${searchEnabled ? "mode-active" : ""}`} onClick={() => setSearchEnabled(value => !value)} disabled={busy} aria-pressed={searchEnabled}>
            <Search size={13} /> {searchEnabled ? "Knowledge search on" : "Search knowledge"}
          </button>
          <span className="composer-hint"><Cpu size={14} /> Runs on this device</span>
          <button className="send-button" type="submit" disabled={busy || !input.trim()} aria-label="Send message"><ArrowUp size={18} /></button>
        </div>
      </form>}
      <p className="footnote">Local model · No API key · Chat history stays in this browser.</p>
    </main>
  );
}
