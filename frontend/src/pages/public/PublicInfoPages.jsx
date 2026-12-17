import React from "react";
import { Link } from "react-router-dom";
import { BRANDING } from "../../config/branding";

export function FeaturesPage() {
  const portals = [
    {
      role: "Administrator Portal",
      accent: "border-t-[#0F766E]",
      items: [
        "Manage departments, academic years, subjects, and batches",
        "Manage student & faculty accounts including CSV/Excel bulk student import",
        "Monitor system health, MongoDB connectivity, AI model registry, and audit logs",
        "Export administrative CSV reports",
      ],
    },
    {
      role: "Faculty / Examiner Portal",
      accent: "border-t-[#0891B2]",
      items: [
        "Build centralized question banks (7 question types) with CSV/Excel import & export",
        "Generate candidate questions from learning materials using local NLP",
        "Create, schedule, and assign examinations with immutable question snapshots",
        "Review AI-assisted descriptive scores, perform manual grading, and publish results",
      ],
    },
    {
      role: "Student Portal",
      accent: "border-t-[#334155]",
      items: [
        "Attend examinations with server-authoritative timer and answer auto-save",
        "View published results, permitted answer explanations, and PDF scorecards",
        "Practice with rule-based adaptive difficulty and view personalized recommendations",
        "Submit feedback or revaluation requests and track resolution status",
      ],
    },
  ];

  return (
    <div className="max-w-6xl mx-auto px-4 py-14">
      <h1 className="font-heading text-3xl font-bold text-[#172B36]">Platform Features</h1>
      <p className="mt-2 text-sm text-[#64748B]">{BRANDING.fullProductName}</p>
      <div className="mt-8 grid grid-cols-1 md:grid-cols-3 gap-6">
        {portals.map((p) => (
          <div key={p.role} className={`bg-white border border-[#DCE4E8] border-t-4 ${p.accent} rounded-lg p-6`}>
            <h2 className="text-lg font-bold text-[#172B36] mb-3">{p.role}</h2>
            <ul className="space-y-2.5 text-sm text-[#64748B] list-disc pl-4">
              {p.items.map((it) => <li key={it}>{it}</li>)}
            </ul>
          </div>
        ))}
      </div>
    </div>
  );
}

export function HowItWorksPage() {
  const steps = [
    { step: "01. Academic Setup", desc: "Administrators configure departments, subjects, batches, and user accounts." },
    { step: "02. Question Bank & NLP", desc: "Faculty create questions or upload study material for NLP-based template generation, then review and approve." },
    { step: "03. Examination Engine", desc: "Faculty publish examinations with immutable question snapshots; students attend with server-side deadlines and auto-save." },
    { step: "04. Explainable Evaluation", desc: "Objective questions are graded deterministically; descriptive answers receive provisional TF-IDF + concept coverage scores for faculty review." },
    { step: "05. Analytics & Practice", desc: "Published results feed topic-wise analytics, explainable recommendations, and adaptive practice." },
  ];

  return (
    <div className="max-w-4xl mx-auto px-4 py-14">
      <h1 className="font-heading text-3xl font-bold text-[#172B36]">How ExamAI Works</h1>
      <div className="mt-8 space-y-4">
        {steps.map((s) => (
          <div key={s.step} className="bg-white border border-[#DCE4E8] rounded-lg p-5">
            <h2 className="text-base font-bold text-[#0F766E]">{s.step}</h2>
            <p className="mt-1 text-sm text-[#64748B]">{s.desc}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

export function AboutPage() {
  return (
    <div className="max-w-4xl mx-auto px-4 py-14">
      <h1 className="font-heading text-3xl font-bold text-[#172B36]">About the Project</h1>
      <div className="mt-6 bg-white border border-[#DCE4E8] rounded-lg p-6 space-y-4 text-sm text-[#64748B] leading-relaxed">
        <p><strong className="text-[#172B36]">Academic Title:</strong> {BRANDING.academicTitle}</p>
        <p><strong className="text-[#172B36]">Platform Name:</strong> {BRANDING.fullProductName}</p>
        <p>
          ExamAI is a final-year engineering project built to demonstrate practical, responsible, and transparent
          application of Natural Language Processing (NLTK, spaCy, TF-IDF, Cosine Similarity) and Machine Learning
          (Scikit-learn Random Forest Classifier) in online examination and assessment management.
        </p>
        <p>
          All AI features run locally using open-source Python libraries without paid LLM APIs. AI-generated questions
          remain drafts until faculty approval, and AI-suggested descriptive marks are provisional until reviewed by faculty.
        </p>
      </div>
    </div>
  );
}

export function ContactPage() {
  return (
    <div className="max-w-4xl mx-auto px-4 py-14">
      <h1 className="font-heading text-3xl font-bold text-[#172B36]">Institutional Contact</h1>
      <div className="mt-6 bg-white border border-[#DCE4E8] rounded-lg p-6 space-y-3 text-sm text-[#64748B]">
        <p><strong className="text-[#172B36]">Platform:</strong> {BRANDING.fullProductName}</p>
        <p><strong className="text-[#172B36]">Support Desk:</strong> Contact your institution's Examination Cell or System Administrator for account provisioning, password resets, and accommodation requests.</p>
      </div>
    </div>
  );
}

export function PrivacyPage() {
  return (
    <div className="max-w-4xl mx-auto px-4 py-14">
      <h1 className="font-heading text-3xl font-bold text-[#172B36]">Privacy Policy</h1>
      <div className="mt-6 bg-white border border-[#DCE4E8] rounded-lg p-6 space-y-3 text-sm text-[#64748B]">
        <p>ExamAI collects only essential academic and examination data required to conduct assessments and generate analytics.</p>
        <p>Examination integrity indicators (such as page visibility and network status events) are used solely as review indicators for faculty and never for automated misconduct penalties or biometric/webcam surveillance.</p>
      </div>
    </div>
  );
}

export function TermsPage() {
  return (
    <div className="max-w-4xl mx-auto px-4 py-14">
      <h1 className="font-heading text-3xl font-bold text-[#172B36]">Terms of Use</h1>
      <div className="mt-6 bg-white border border-[#DCE4E8] rounded-lg p-6 space-y-3 text-sm text-[#64748B]">
        <p>Users must access only their authorized academic resources. Automated scraping, sharing examination keys, or attempting unauthorized access is prohibited.</p>
      </div>
    </div>
  );
}

export function ForgotPasswordPage() {
  const [email, setEmail] = React.useState("");
  const [msg, setMsg] = React.useState("");
  const [devToken, setDevToken] = React.useState("");
  const [err, setErr] = React.useState("");
  const [submitting, setSubmitting] = React.useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setErr("");
    setMsg("");
    setSubmitting(true);
    try {
      const res = await fetch(`${import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1"}/auth/forgot-password`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email }),
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json.message || "Request failed");
      setMsg(json.message);
      if (json.data?.devResetToken) setDevToken(json.data.devResetToken);
    } catch (ex) {
      setErr(ex.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-[75vh] flex items-center justify-center px-4 py-12">
      <div className="bg-white border border-[#DCE4E8] rounded-xl p-8 max-w-md w-full space-y-4">
        <h1 className="font-heading text-2xl font-bold text-[#172B36]">Password Recovery</h1>
        <p className="text-sm text-[#64748B]">Enter your registered email to generate a password reset token.</p>
        {err && <div className="p-3 rounded-lg bg-[#DC2626]/10 border border-[#DC2626]/30 text-xs text-[#DC2626]">{err}</div>}
        {msg && <div className="p-3 rounded-lg bg-[#15803D]/10 border border-[#15803D]/30 text-xs text-[#15803D]">{msg}</div>}
        {devToken && (
          <div className="p-3 rounded-lg bg-[#F4F7F9] border border-[#DCE4E8] text-xs space-y-1">
            <p className="font-semibold text-[#172B36]">Development Reset Token:</p>
            <code className="block break-all text-[#0F766E]">{devToken}</code>
            <Link to={`/reset-password?token=${encodeURIComponent(devToken)}`} className="inline-block font-semibold text-[#0891B2] hover:underline pt-1">
              Proceed to Reset Password →
            </Link>
          </div>
        )}
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="ui-label">Email Address</label>
            <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@examai.edu" className="ui-input" />
          </div>
          <button type="submit" disabled={submitting} className="w-full h-[42px] rounded-lg bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E] disabled:opacity-50">
            {submitting ? "Requesting..." : "Request Reset Token"}
          </button>
        </form>
        <div className="flex justify-between text-xs text-[#64748B] pt-2">
          <Link to="/login" className="text-[#0F766E] font-semibold hover:underline">Back to Sign In</Link>
          <Link to="/reset-password" className="text-[#0F766E] font-semibold hover:underline">Have a token?</Link>
        </div>
      </div>
    </div>
  );
}

export function ResetPasswordPage() {
  const params = new URLSearchParams(window.location.search);
  const [token, setToken] = React.useState(params.get("token") || "");
  const [newPassword, setNewPassword] = React.useState("");
  const [msg, setMsg] = React.useState("");
  const [err, setErr] = React.useState("");
  const [submitting, setSubmitting] = React.useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setErr("");
    setMsg("");
    setSubmitting(true);
    try {
      const res = await fetch(`${import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1"}/auth/reset-password`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token, newPassword }),
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json.message || "Reset failed");
      setMsg(json.message);
    } catch (ex) {
      setErr(ex.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-[75vh] flex items-center justify-center px-4 py-12">
      <div className="bg-white border border-[#DCE4E8] rounded-xl p-8 max-w-md w-full space-y-4">
        <h1 className="font-heading text-2xl font-bold text-[#172B36]">Reset Password</h1>
        <p className="text-sm text-[#64748B]">Enter your reset token and choose a strong new password.</p>
        {err && <div className="p-3 rounded-lg bg-[#DC2626]/10 border border-[#DC2626]/30 text-xs text-[#DC2626]">{err}</div>}
        {msg && <div className="p-3 rounded-lg bg-[#15803D]/10 border border-[#15803D]/30 text-xs text-[#15803D]">{msg}</div>}
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="ui-label">Reset Token</label>
            <input type="text" required value={token} onChange={(e) => setToken(e.target.value)} placeholder="Paste reset token" className="ui-input" />
          </div>
          <div>
            <label className="ui-label">New Password</label>
            <input type="password" required value={newPassword} onChange={(e) => setNewPassword(e.target.value)} placeholder="Min 8 chars, upper, lower & digit" className="ui-input" />
          </div>
          <button type="submit" disabled={submitting} className="w-full h-[42px] rounded-lg bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E] disabled:opacity-50">
            {submitting ? "Resetting..." : "Reset Password"}
          </button>
        </form>
        <div className="text-center text-xs pt-2">
          <Link to="/login" className="text-[#0F766E] font-semibold hover:underline">Return to Sign In</Link>
        </div>
      </div>
    </div>
  );
}

export function UnauthorizedPage() {
  return (
    <div className="min-h-[70vh] flex flex-col items-center justify-center px-4 text-center">
      <h1 className="font-heading text-3xl font-bold text-[#172B36]">403 – Unauthorized</h1>
      <p className="mt-2 text-sm text-[#64748B]">You do not have permission to access this page.</p>
      <Link to="/" className="mt-5 h-10 px-4 bg-[#0F766E] text-white rounded-lg text-sm font-semibold inline-flex items-center">Return Home</Link>
    </div>
  );
}

export function NotFoundPage() {
  return (
    <div className="min-h-[70vh] flex flex-col items-center justify-center px-4 text-center">
      <h1 className="font-heading text-3xl font-bold text-[#172B36]">404 – Page Not Found</h1>
      <p className="mt-2 text-sm text-[#64748B]">The page you requested does not exist.</p>
      <Link to="/" className="mt-5 h-10 px-4 bg-[#0F766E] text-white rounded-lg text-sm font-semibold inline-flex items-center">Return Home</Link>
    </div>
  );
}
