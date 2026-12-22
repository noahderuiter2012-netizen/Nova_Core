import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { AlertTriangle, CheckCircle2, Clock3, ShieldCheck, Trash2 } from "lucide-react";

type Assessment = {
  assessment: "likely_suspicious" | "inconclusive" | "likely_legitimate";
  risk_level: "low" | "medium" | "high" | "unknown";
  confidence: number;
  reasons: string[];
  red_flags: string[];
  missing_information: string[];
  recommended_actions: string[];
};
type Case = {
  id: string;
  domain: string | null;
  assessment: Assessment;
  verification_status: "not_verified";
  created_at: string | null;
};
type GuardianPanelProps = {
  request: (path: string, init?: RequestInit) => Promise<any>;
  signedIn: boolean;
};

const verdictLabels = {
  likely_suspicious: "Potential warning signs",
  inconclusive: "Inconclusive",
  likely_legitimate: "No clear warning signs",
};

export default function GuardianPanel({ request, signedIn }: GuardianPanelProps) {
  const [material, setMaterial] = useState("");
  const [domain, setDomain] = useState("");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [result, setResult] = useState<Case | null>(null);
  const [cases, setCases] = useState<Case[]>([]);

  async function loadCases() {
    try {
      setCases(await request("/guardian/cases"));
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Could not load Guardian cases.");
    }
  }

  useEffect(() => {
    if (signedIn) void loadCases();
  }, [signedIn]);

  async function removeCase(id: string) {
    try {
      await request(`/guardian/cases/${id}`, { method: "DELETE" });
      setCases(current => current.filter(item => item.id !== id));
      if (result?.id === id) setResult(null);
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Could not delete this case.");
    }
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!signedIn || busy || material.trim().length < 10) return;
    setBusy(true);
    setNotice("");
    setResult(null);
    try {
      const item = await request("/guardian/triage", {
        method: "POST",
        body: JSON.stringify({ material: material.trim(), domain: domain.trim() || null }),
      });
      setResult(item);
      setMaterial("");
      await loadCases();
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Guardian could not analyse this submission.");
    } finally {
      setBusy(false);
    }
  }

  function renderList(title: string, items: string[], className = "") {
    if (!items.length) return null;
    return (
      <section className={`guardian-result-section ${className}`}>
        <h3>{title}</h3>
        <ul>{items.map((item, index) => <li key={index}>{item}</li>)}</ul>
      </section>
    );
  }

  return (
    <div className="guardian-view">
      <header className="guardian-heading">
        <div className="eyebrow"><ShieldCheck size={14} /> DIGITAL SAFETY INTELLIGENCE</div>
        <h1>Guardian</h1>
        <p>Review suspicious messages or domains with a cautious, evidence-aware first assessment.</p>
      </header>

      {!signedIn && <div className="guardian-notice">Sign in to create and save private cases.</div>}
      <form className="guardian-form" onSubmit={submit}>
        <label htmlFor="guardian-domain">Public domain (optional)</label>
        <input id="guardian-domain" value={domain} onChange={event => setDomain(event.target.value)}
          placeholder="example.com" maxLength={2048} disabled={!signedIn || busy} />
        <label htmlFor="guardian-material">Suspicious message or details</label>
        <textarea id="guardian-material" value={material} onChange={event => setMaterial(event.target.value)}
          placeholder="Paste the message text or describe what concerned you. Do not include passwords, verification codes, payment details, or sensitive personal information."
          rows={7} maxLength={12000} disabled={!signedIn || busy} />
        <div className="guardian-form-bottom">
          <span>{material.length.toLocaleString()} / 12,000 characters</span>
          <button type="submit" disabled={!signedIn || busy || material.trim().length < 10}>
            <ShieldCheck size={15} /> {busy ? "Analysing…" : "Analyse submission"}
          </button>
        </div>
      </form>

      <div className="guardian-disclaimer">
        <AlertTriangle size={16} />
        <p><strong>Important limitation:</strong> this first version analyses only the material you submit. It does not visit websites, check live threat feeds, or independently verify claims. Results are preliminary, not proof.</p>
      </div>

      {notice && <div className="guardian-notice" role="status">{notice}</div>}

      {result && (
        <article className="guardian-result">
          <div className="guardian-result-top">
            <div>
              <span className="guardian-kicker">PRELIMINARY ASSESSMENT</span>
              <h2>{verdictLabels[result.assessment.assessment]}</h2>
              {result.domain && <span className="guardian-domain">{result.domain}</span>}
            </div>
            <span className={`guardian-risk risk-${result.assessment.risk_level}`}>{result.assessment.risk_level.toUpperCase()} RISK</span>
          </div>
          <div className="guardian-verification"><Clock3 size={13} /> NOT INDEPENDENTLY VERIFIED · MODEL ESTIMATE: {Math.round(result.assessment.confidence * 100)}%</div>
          {renderList("Why it reached this assessment", result.assessment.reasons)}
          {renderList("Potential warning signs", result.assessment.red_flags, "guardian-flags")}
          {renderList("What is still missing", result.assessment.missing_information)}
          {renderList("Safer next steps", result.assessment.recommended_actions)}
        </article>
      )}

      <section className="guardian-history">
        <div className="guardian-history-heading"><h2>Recent cases</h2><span>{cases.length}</span></div>
        {!cases.length ? <p className="guardian-empty">Your saved Guardian cases will appear here.</p> : cases.map(item => (
          <article className="guardian-case" key={item.id}>
            <div className="guardian-case-icon"><CheckCircle2 size={15} /></div>
            <div className="guardian-case-copy">
              <strong>{item.domain || "Submitted message"}</strong>
              <span>{verdictLabels[item.assessment.assessment]} · Not independently verified</span>
            </div>
            <span className={`guardian-risk risk-${item.assessment.risk_level}`}>{item.assessment.risk_level}</span>
            <button className="guardian-delete" onClick={() => void removeCase(item.id)} aria-label="Delete case"><Trash2 size={14} /></button>
          </article>
        ))}
      </section>
    </div>
  );
}
