import { useEffect, useRef, useState } from "react";
import type { FormEvent, KeyboardEvent } from "react";
import type { MLCEngine } from "@mlc-ai/web-llm";
import { ArrowUp, Cpu, Plus, Sparkles, Trash2 } from "lucide-react";

const MODEL_ID = "Qwen2.5-0.5B-Instruct-q4f16_1-MLC";
const HISTORY_KEY = "nova.local.chat.v1";
type LocalMessage = { role: "user" | "assistant"; content: string };

const SYSTEM_PROMPT = [
  "You are NOVA, a capable personal AI assistant.",
  "Be clear, thoughtful, practical, and honest about uncertainty.",
  "Use a calm, composed voice with occasional subtle wit.",
  "Never claim to have performed actions or accessed information you do not have.",
  "You are running locally on the user's device. You cannot browse the web or control other apps unless a connected tool is explicitly provided.",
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
      const stream = await engine.chat.completions.create({
        messages: [
          { role: "system", content: SYSTEM_PROMPT },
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
        <span className="wordmark"><span className="brand-dot" />NOVA</span>
        <div className="topbar-right">
          <span className="connection"><i /> ON-DEVICE MODE</span>
          <button className="local-clear" onClick={clearChat} disabled={!messages.length || busy} aria-label="Clear conversation"><Trash2 size={15} /></button>
        </div>
      </header>

      {messages.length === 0 ? (
        <section className="main-stage">
          <div className="welcome">
            <div className="orb-wrap" aria-label="NOVA energy core">
              <div className="orb-ring ring-one" /><div className="orb-ring ring-two" /><div className="orb-ring ring-three" /><div className="orb-glow" />
              <div className="orb"><div className="orb-highlight" /></div>
            </div>
            <div className="welcome-copy">
              <div className="eyebrow"><Sparkles size={12} /> PERSONAL AI SYSTEM</div>
              <h1>Let's bring NOVA online.</h1>
              <p>Your first NOVA model runs directly on this device.</p>
            </div>
            <div className="local-model-panel">
              <div className="local-model-title"><Cpu size={15} /> LOCAL AI · QWEN 0.5B</div>
              <p>{status}</p>
              {loading && <div className="model-progress"><span style={{ width: `${progress}%` }} /></div>}
              <button className="signin-button" onClick={() => void loadModel()} disabled={loading || ready}>
                {loading ? `Preparing NOVA · ${progress}%` : ready ? "NOVA is ready" : "Load NOVA's AI model"}
              </button>
              <span>First setup downloads roughly 1 GB. Use Wi-Fi and keep this page open. After loading, responses are generated on your device.</span>
            </div>
          </div>
        </section>
      ) : (
        <section className="main-stage">
          <div className="chat-scroll"><div className="chat-content">
            {messages.map((message, index) => (
              <article key={index} className={`message message-${message.role}`}>
                {message.role === "assistant" && <span className="assistant-mark"><Sparkles size={14} /></span>}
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
          <span className="composer-hint"><Cpu size={14} /> Runs on this device</span>
          <button className="send-button" type="submit" disabled={busy || !input.trim()} aria-label="Send message"><ArrowUp size={18} /></button>
        </div>
      </form>}
      <p className="footnote">Local model · No API key · Chat history stays in this browser.</p>
    </main>
  );
}
