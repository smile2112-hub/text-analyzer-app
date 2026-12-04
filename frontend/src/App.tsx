import { useCallback, useEffect, useMemo, useState } from "react";

type User = {
  id: string;
  email: string;
  created_at: string;
};

type Analysis = {
  analysis_text: string;
  word_count: number;
  model_used: string;
  created_at: string;
};

type SubmissionSummary = {
  id: string;
  created_at: string;
  status: string;
  analysis: Analysis | null;
};

type Submission = SubmissionSummary & {
  items: Array<{ position: number; content: string; word_count: number }>;
};

type AuthMode = "login" | "signup";
type Page = "write" | "history";

const TEXT_COUNT = 10;
const MIN_WORDS = 150;
const MAX_WORDS = 250;

class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function apiErrorMessage(payload: unknown, status: number): string {
  const detail = isRecord(payload) ? payload.detail : null;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    const messages = detail.flatMap((item) =>
      isRecord(item) && typeof item.msg === "string" ? [item.msg] : [],
    );
    if (messages.length > 0) return messages.join(". ");
  }
  if (status === 401) return "Your session has expired. Please sign in again.";
  if (status === 503) return "The AI service is unavailable. Please try again shortly.";
  return `The server returned an error (HTTP ${status}). Please try again.`;
}

function countWords(value: string): number {
  return value.match(/[\p{L}\p{N}_]+(?:['’][\p{L}\p{N}_]+)*/gu)?.length ?? 0;
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body) headers.set("Content-Type", "application/json");
  if (options.method && options.method !== "GET") {
    headers.set("X-Requested-With", "TextAnalyzer");
  }

  let response: Response;
  try {
    response = await fetch(path, {
      ...options,
      headers,
      credentials: "include",
    });
  } catch {
    throw new Error("Could not reach the server. Check its status and try again.");
  }
  if (!response.ok) {
    const responseText = await response.text();
    let payload: unknown = null;
    if (responseText) {
      try {
        payload = JSON.parse(responseText) as unknown;
      } catch {
        payload = null;
      }
    }
    throw new ApiError(apiErrorMessage(payload, response.status), response.status);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

function Icon({
  name,
  size = 18,
}: {
  name: "sparkle" | "grid" | "clock" | "arrow" | "check" | "book";
  size?: number;
}) {
  const common = {
    width: size,
    height: size,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.7,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
    "aria-hidden": true as const,
  };
  if (name === "sparkle") {
    return (
      <svg {...common}>
        <path d="m12 3 1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3Z" />
        <path d="m19 16 .9 2.1L22 19l-2.1.9L19 22l-.9-2.1L16 19l2.1-.9L19 16Z" />
      </svg>
    );
  }
  if (name === "grid") {
    return (
      <svg {...common}>
        <rect x="3.5" y="3.5" width="7" height="7" rx="1.5" />
        <rect x="13.5" y="3.5" width="7" height="7" rx="1.5" />
        <rect x="3.5" y="13.5" width="7" height="7" rx="1.5" />
        <rect x="13.5" y="13.5" width="7" height="7" rx="1.5" />
      </svg>
    );
  }
  if (name === "clock") {
    return (
      <svg {...common}>
        <circle cx="12" cy="12" r="8.5" />
        <path d="M12 7v5l3.2 2" />
      </svg>
    );
  }
  if (name === "arrow") {
    return (
      <svg {...common}>
        <path d="M5 12h14M13 6l6 6-6 6" />
      </svg>
    );
  }
  if (name === "check") {
    return (
      <svg {...common}>
        <path d="m5 12 4 4L19 6" />
      </svg>
    );
  }
  return (
    <svg {...common}>
      <path d="M4.5 5.5A2.5 2.5 0 0 1 7 3h10a2.5 2.5 0 0 1 2.5 2.5V21L12 16l-7.5 5V5.5Z" />
      <path d="M8.5 7h7M8.5 10h7" />
    </svg>
  );
}

function AuthScreen({
  onAuthenticated,
  serviceError,
}: {
  onAuthenticated: (user: User) => void;
  serviceError: string;
}) {
  const [mode, setMode] = useState<AuthMode>("signup");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const user = await request<User>(`/auth/${mode}`, {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      onAuthenticated(user);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not sign in.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="auth-layout">
      <section className="auth-story">
        <a className="brand brand-light" href="/" aria-label="Text Analyzer home">
          <span className="brand-mark"><Icon name="sparkle" size={20} /></span>
          <span>Text Analyzer</span>
        </a>
        <div className="story-copy">
          <span className="eyebrow eyebrow-light">A little more perspective</span>
          <h1>Make sense of<br />what you <em>write.</em></h1>
          <p>Ten pieces of writing. One thoughtful view of the ideas, feelings, and patterns running through them.</p>
        </div>
        <div className="story-note">
          <span className="note-line" />
          <span>Your words, seen together.</span>
        </div>
        <div className="story-art art-auth" aria-hidden="true">
          <span className="art-ring ring-one" />
          <span className="art-ring ring-two" />
          <span className="art-dot dot-one" />
          <span className="art-dot dot-two" />
          <span className="art-dot dot-three" />
        </div>
      </section>

      <section className="auth-panel">
        <div className="auth-form-wrap">
          <div className="form-heading">
            <span className="eyebrow">{mode === "signup" ? "A space of your own" : "Welcome back"}</span>
            <h2>{mode === "signup" ? "Create your account" : "Sign in to continue"}</h2>
            <p>{mode === "signup" ? "Save your reflections and return whenever you like." : "Your past reflections are right where you left them."}</p>
          </div>
          {serviceError && <div className="error-banner" role="alert">{serviceError}</div>}
          <form onSubmit={submit} className="auth-form">
            <label htmlFor="email">Email address</label>
            <input id="email" type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} required maxLength={320} />
            <label htmlFor="password">Password</label>
            <input id="password" type="password" autoComplete={mode === "signup" ? "new-password" : "current-password"} value={password} onChange={(event) => setPassword(event.target.value)} placeholder="At least 8 characters" required minLength={8} maxLength={128} />
            {error && <div className="error-banner" role="alert">{error}</div>}
            <button className="button button-dark auth-submit" type="submit" disabled={busy}>
              {busy ? "One moment..." : mode === "signup" ? "Create account" : "Sign in"}
              {!busy && <Icon name="arrow" size={17} />}
            </button>
          </form>
          <p className="auth-switch">
            {mode === "signup" ? "Already have an account?" : "New to Text Analyzer?"}
            <button type="button" onClick={() => { setError(""); setMode(mode === "signup" ? "login" : "signup"); }}>
              {mode === "signup" ? "Sign in" : "Create an account"}
            </button>
          </p>
          <p className="privacy-note">Your account is private. Your writing stays yours.</p>
        </div>
      </section>
    </main>
  );
}

function TextEntry({
  index,
  value,
  onChange,
}: {
  index: number;
  value: string;
  onChange: (value: string) => void;
}) {
  const words = countWords(value);
  const valid = words >= MIN_WORDS && words <= MAX_WORDS;
  const touched = value.trim().length > 0;

  return (
    <article className={`text-card ${touched && !valid ? "text-card-invalid" : ""}`}>
      <div className="text-card-top">
        <div className="text-card-label">
          <span className="text-number">{String(index + 1).padStart(2, "0")}</span>
          <label htmlFor={`text-${index}`}>Text {index + 1}</label>
        </div>
        <span className={`word-count ${valid ? "word-count-valid" : ""}`}>
          {valid && <Icon name="check" size={13} />}
          {words} <span>{words === 1 ? "word" : "words"}</span>
        </span>
      </div>
      <textarea
        id={`text-${index}`}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder="Write a reflection, idea, observation, or moment..."
        rows={6}
        aria-describedby={`help-${index}`}
        aria-invalid={touched && !valid}
      />
      <div className="text-card-bottom" id={`help-${index}`}>
        <span>150–250 words required</span>
        <span className={words > MAX_WORDS ? "word-limit-over" : ""}>
          {words < MIN_WORDS ? `Add ${MIN_WORDS - words} more words` : words > MAX_WORDS ? `${words - MAX_WORDS} over limit` : "Valid"}
        </span>
      </div>
    </article>
  );
}

function App() {
  const [user, setUser] = useState<User | null>(null);
  const [loadingUser, setLoadingUser] = useState(true);
  const [page, setPage] = useState<Page>("write");
  const [texts, setTexts] = useState<string[]>(() => Array(TEXT_COUNT).fill(""));
  const [submissions, setSubmissions] = useState<SubmissionSummary[]>([]);
  const [selected, setSelected] = useState<Submission | null>(null);
  const [submissionsLoading, setSubmissionsLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [signingOut, setSigningOut] = useState(false);
  const [error, setError] = useState("");
  const [historyError, setHistoryError] = useState("");
  const [serviceError, setServiceError] = useState("");
  const [signOutError, setSignOutError] = useState("");
  const [notice, setNotice] = useState("");

  const validCount = useMemo(
    () => texts.filter((text) => countWords(text) >= MIN_WORDS && countWords(text) <= MAX_WORDS).length,
    [texts],
  );
  const totalWords = useMemo(
    () => texts.reduce((total, text) => total + countWords(text), 0),
    [texts],
  );

  const loadHistory = useCallback(async () => {
    setSubmissionsLoading(true);
    setHistoryError("");
    try {
      const items = await request<SubmissionSummary[]>("/submissions?limit=50");
      setSubmissions(items);
    } catch (reason) {
      setHistoryError(reason instanceof Error ? reason.message : "Could not load history.");
    } finally {
      setSubmissionsLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    request<User>("/auth/me")
      .then((currentUser) => {
        if (active) {
          setUser(currentUser);
          void loadHistory();
        }
      })
      .catch((reason: unknown) => {
        if (active) {
          setUser(null);
          if (!(reason instanceof ApiError && reason.status === 401)) {
            setServiceError(reason instanceof Error ? reason.message : "The service is unavailable.");
          }
        }
      })
      .finally(() => {
        if (active) setLoadingUser(false);
      });
    return () => { active = false; };
  }, [loadHistory]);

  function updateText(index: number, value: string) {
    setTexts((current) => current.map((text, position) => position === index ? value : text));
    setError("");
    setNotice("");
  }

  function showNewTexts() {
    setPage("write");
    setSelected(null);
    setError("");
  }

  function handleAuthenticated(authenticatedUser: User) {
    setServiceError("");
    setUser(authenticatedUser);
    void loadHistory();
  }

  async function submitTexts(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setNotice("");
    if (validCount !== TEXT_COUNT) {
      setError("Each reflection needs to be between 150 and 250 words before you can continue.");
      return;
    }
    setSubmitting(true);
    try {
      const result = await request<Submission>("/submissions", {
        method: "POST",
        body: JSON.stringify({ texts: texts.map((content) => ({ content })) }),
      });
      setSelected(result);
      setTexts(Array(TEXT_COUNT).fill(""));
      await loadHistory();
      setNotice("Your reflections have been brought together.");
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Your reflections could not be analyzed.");
    } finally {
      setSubmitting(false);
    }
  }

  async function openSubmission(id: string) {
    setHistoryError("");
    setSelected(null);
    try {
      const result = await request<Submission>(`/submissions/${id}`);
      setSelected(result);
      setPage("write");
    } catch (reason) {
      setHistoryError(reason instanceof Error ? reason.message : "Could not open this reflection.");
    }
  }

  async function signOut() {
    setSigningOut(true);
    setSignOutError("");
    try {
      await request<void>("/auth/logout", { method: "POST" });
      setUser(null);
      setSubmissions([]);
      setSelected(null);
      setTexts(Array(TEXT_COUNT).fill(""));
      setError("");
      setHistoryError("");
    } catch (reason) {
      setSignOutError(reason instanceof Error ? reason.message : "Could not sign out.");
    } finally {
      setSigningOut(false);
    }
  }

  if (loadingUser) {
    return <main className="loading-screen"><span>Loading your account…</span></main>;
  }

  if (!user) return <AuthScreen onAuthenticated={handleAuthenticated} serviceError={serviceError} />;

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <button className="brand brand-button" type="button" onClick={showNewTexts} aria-label="Text Analyzer home">
          <span className="brand-mark"><Icon name="sparkle" size={19} /></span>
          <span>Text Analyzer</span>
        </button>
        <button className="sidebar-caption" type="button" onClick={showNewTexts}>YOUR SPACE</button>
        <nav className="sidebar-nav" aria-label="Main navigation">
          <button type="button" className={page === "write" ? "nav-link nav-link-active" : "nav-link"} onClick={showNewTexts}>
            New text set
          </button>
          <button type="button" className={page === "history" ? "nav-link nav-link-active" : "nav-link"} onClick={() => { setPage("history"); setSelected(null); void loadHistory(); }}>
            <Icon name="clock" size={17} /> Your history
            {submissions.length > 0 && <span className="nav-count">{submissions.length}</span>}
          </button>
        </nav>
        <div className="sidebar-spacer" />
        <div className="sidebar-note">
          <span className="sidebar-note-icon"><Icon name="sparkle" size={16} /></span>
          <p>Small moments make a bigger picture.</p>
        </div>
        <div className="sidebar-user">
          <span className="avatar">{user.email.slice(0, 1).toUpperCase()}</span>
          <span className="user-email" title={user.email}>{user.email}</span>
          <button className="signout-button" type="button" onClick={() => void signOut()} disabled={signingOut}>
            {signingOut ? "Signing out…" : "Sign out"}
          </button>
        </div>
      </aside>

      <main className="main-panel">
        <header className="topbar">
          <div className="breadcrumb">
            <button type="button" onClick={showNewTexts}>Your space</button>
            <span className="breadcrumb-dot">/</span>
            <strong>{page === "write" ? selected ? "Your analysis" : "New text set" : "Your history"}</strong>
          </div>
          <span className="topbar-date">{new Intl.DateTimeFormat("en", { weekday: "short", month: "short", day: "numeric" }).format(new Date())}</span>
        </header>
        {signOutError && <div className="error-banner global-error" role="alert">{signOutError}</div>}

        {page === "write" && (
          <section className="content-wrap">
            {selected ? (
              <AnalysisView submission={selected} onNew={() => { setSelected(null); setPage("write"); }} />
            ) : (
              <>
                <div className="page-intro">
                  <div className="intro-copy">
                    <span className="eyebrow"><span className="eyebrow-dot" /> TEXT ANALYZER</span>
                    <h1>Analyze ten<br />pieces of <em>writing.</em></h1>
                    <p>Enter ten texts. Get one combined analysis of their themes, tone, and key takeaways.</p>
                  </div>
                  <div className="intro-art" aria-hidden="true">
                    <span className="art-orbit orbit-one" /><span className="art-orbit orbit-two" />
                    <span className="orbit-center"><Icon name="sparkle" size={24} /></span>
                    <span className="orbit-point point-one" /><span className="orbit-point point-two" /><span className="orbit-point point-three" />
                  </div>
                </div>
                {notice && <div className="success-banner"><Icon name="check" size={17} />{notice}<button onClick={() => setNotice("")} aria-label="Dismiss message">×</button></div>}
                <form onSubmit={submitTexts} className="reflection-form">
                  <div className="section-heading">
                    <div><h2>Your ten texts</h2><p>Each text must contain 150–250 words.</p></div>
                    <div className="progress-pill"><span className="progress-value">{String(validCount).padStart(2, "0")}</span><span> / 10 ready</span></div>
                  </div>
                  <div className="progress-track"><span style={{ width: `${validCount * 10}%` }} /></div>
                  <div className="text-grid">
                    {texts.map((text, index) => <TextEntry key={index} index={index} value={text} onChange={(value) => updateText(index, value)} />)}
                  </div>
                  {error && <div className="error-banner form-error" role="alert">{error}</div>}
                  <div className="submit-row">
                    <div className="submit-meta"><span className="submit-meta-icon"><Icon name="book" size={16} /></span><span>{totalWords.toLocaleString()} words across your reflections</span></div>
                    <button className="button button-dark submit-button" type="submit" aria-describedby="submit-hint" disabled={submitting || validCount !== TEXT_COUNT}>
                      {submitting ? <><span className="button-spinner" />Finding the threads...</> : <>Find the bigger picture<Icon name="arrow" size={17} /></>}
                    </button>
                  </div>
                  <p className="submit-hint" id="submit-hint" aria-live="polite">
                    {validCount === TEXT_COUNT ? "All ten texts are ready to analyze." : `${validCount} of 10 ready. Each text needs 150–250 words.`}
                  </p>
                  <p className="privacy-inline">Your reflections are private and only visible to you.</p>
                </form>
              </>
            )}
          </section>
        )}

        {page === "history" && (
          <section className="content-wrap history-page">
            <div className="page-intro history-intro">
              <div className="intro-copy">
                <span className="eyebrow"><span className="eyebrow-dot" /> YOUR WORDS, OVER TIME</span>
                <h1>A trail of<br /><em>thoughts.</em></h1>
                <p>Each set of reflections is a little snapshot of where your mind has been.</p>
              </div>
              <div className="intro-art intro-art-history" aria-hidden="true"><span className="history-sun" /><span className="history-line line-a" /><span className="history-line line-b" /><span className="history-line line-c" /><span className="history-star">✳</span></div>
            </div>
            <div className="section-heading history-heading">
              <div><h2>Past reflections</h2><p>{submissions.length} {submissions.length === 1 ? "collection" : "collections"} saved</p></div>
              <button className="button button-light" type="button" onClick={showNewTexts}>New text set<Icon name="arrow" size={16} /></button>
            </div>
            {historyError && <div className="error-banner" role="alert">{historyError}</div>}
            {submissionsLoading ? (
              <div className="empty-state"><span className="loading-mark"><Icon name="sparkle" size={19} /></span><p>Gathering your reflections...</p></div>
            ) : submissions.length === 0 ? (
              <div className="empty-state"><span className="empty-icon"><Icon name="book" size={23} /></span><h3>No saved analyses yet</h3><p>Your completed text sets and analyses will appear here.</p><button className="button button-dark" type="button" onClick={showNewTexts}>Start a text set<Icon name="arrow" size={16} /></button></div>
            ) : (
              <div className="history-list">
                {submissions.map((submission, index) => (
                  <button className="history-card" key={submission.id} onClick={() => void openSubmission(submission.id)}>
                    <span className="history-index">{String(submissions.length - index).padStart(2, "0")}</span>
                    <span className="history-card-content">
                      <span className="history-card-date">{new Intl.DateTimeFormat("en", { month: "long", day: "numeric", year: "numeric" }).format(new Date(submission.created_at))}</span>
                      <span className="history-card-title">{submission.analysis?.analysis_text ?? "Analysis not available"}</span>
                      <span className="history-card-meta">10 reflections <span>·</span> {submission.analysis?.word_count ?? 0} word analysis</span>
                    </span>
                    <span className="history-card-arrow"><Icon name="arrow" size={17} /></span>
                  </button>
                ))}
              </div>
            )}
          </section>
        )}
        <footer className="main-footer"><span>TEXT ANALYZER</span><span>A little more perspective, one reflection at a time.</span></footer>
      </main>
    </div>
  );
}

function AnalysisView({
  submission,
  onNew,
}: {
  submission: Submission;
  onNew: () => void;
}) {
  const analysis = submission.analysis;
  return (
    <section className="analysis-page">
      <div className="analysis-header">
        <span className="eyebrow"><span className="eyebrow-dot" /> A MOMENT OF CLARITY</span>
        <div className="analysis-art" aria-hidden="true"><span className="analysis-halo halo-one" /><span className="analysis-halo halo-two" /><span className="analysis-core"><Icon name="sparkle" size={26} /></span></div>
        <h1>The threads<br />that <em>connect.</em></h1>
        <p>Something meaningful can emerge when we look at the whole.</p>
      </div>
      <article className="analysis-card">
        <div className="analysis-card-top"><span><Icon name="sparkle" size={16} /> YOUR COMBINED ANALYSIS</span><span>{analysis?.word_count ?? 0} / 100 words</span></div>
        <p className="analysis-text">{analysis?.analysis_text ?? "No analysis was saved for this set of reflections."}</p>
        <div className="analysis-card-bottom"><span>Based on your ten reflections</span><span>{analysis?.model_used ?? "AI analysis"}</span></div>
      </article>
      <div className="reflection-snapshot">
        <div className="snapshot-heading"><span className="eyebrow">THE NOTES BEHIND THE PICTURE</span><span>{submission.items.length} reflections</span></div>
        <div className="snapshot-grid">{submission.items.map((item) => <article className="snapshot-card" key={item.position}><span>{String(item.position).padStart(2, "0")}</span><p>{item.content}</p><small>{item.word_count} words</small></article>)}</div>
      </div>
      <div className="analysis-actions"><span>Every big picture begins with small observations.</span><button className="button button-dark" onClick={onNew}>Start a new reflection<Icon name="arrow" size={16} /></button></div>
    </section>
  );
}

export default App;
