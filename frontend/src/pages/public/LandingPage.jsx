import React, { useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight, Sparkles, CheckCircle2, ShieldCheck, BarChart3,
  Clock, FileText, Brain, ChevronDown, BookOpenCheck, Users, Layers,
} from "lucide-react";

const WORKFLOW_STEPS = [
  { num: "01", title: "Create & Structure", desc: "Faculty configure examinations, durations, rubrics, and generate or select approved questions." },
  { num: "02", title: "Schedule & Assign", desc: "Bind examinations to departments, batches, and eligible student cohorts with clear rules." },
  { num: "03", title: "Conduct Online", desc: "Students attend through a focused examination workspace with server-authoritative timing and auto-save." },
  { num: "04", title: "Evaluate & Review", desc: "Objective items score deterministically; descriptive responses receive provisional NLP-assisted scoring for faculty approval." },
  { num: "05", title: "Publish Results", desc: "Faculty finalize marks, release scorecards, and unlock permitted answer explanations." },
  { num: "06", title: "Analyse & Improve", desc: "Students and faculty review topic-wise performance insights and adaptive practice recommendations." },
];

const ROLE_TABS = [
  {
    id: "admin",
    label: "Administrators",
    heading: "Centralized Institutional Governance",
    desc: "Manage departments, academic years, subjects, batches, user provisioning, and system-wide audit logs from a unified control plane.",
    bullets: [
      "Department, subject, batch, and enrollment lifecycle management",
      "Faculty & student provisioning with CSV/Excel bulk import",
      "Real-time examination governance, analytics, and audit trails",
    ],
  },
  {
    id: "faculty",
    label: "Faculty & Examiners",
    heading: "Intelligent Authoring & Evaluation Workspace",
    desc: "Build structured question banks, generate NLP candidate questions from study material, and review AI-assisted descriptive grading.",
    bullets: [
      "7 supported question formats with CSV/Excel import & export",
      "Local NLP question generation with mandatory faculty approval",
      "Provisional TF-IDF & concept-coverage scoring with full manual override",
    ],
  },
  {
    id: "student",
    label: "Students",
    heading: "Focused Examination & Learning Insights",
    desc: "Attend scheduled assessments reliably, track published scorecards, and strengthen weak topics through adaptive practice.",
    bullets: [
      "Distraction-free exam workspace with question palette and auto-save",
      "Downloadable PDF scorecards and permitted answer reviews",
      "Adaptive practice sessions and topic-level recommendations",
    ],
  },
];

const FAQS = [
  {
    q: "How does AI question generation work?",
    a: "Faculty supply study material or topic notes. Local NLP pipelines extract key concepts and entities to draft candidate MCQ, True/False, Fill-in-the-Blanks, Short Answer, and Descriptive questions for faculty review.",
  },
  {
    q: "How are descriptive answers evaluated?",
    a: "Descriptive responses are compared against the faculty's reference answer and expected concepts using TF-IDF cosine similarity and keyword coverage to produce a provisional score for faculty review.",
  },
  {
    q: "Can faculty modify AI-suggested marks?",
    a: "Yes. AI-assisted descriptive scores are strictly provisional. Faculty can adjust marks, add qualitative feedback, and must approve results before publication.",
  },
  {
    q: "How are online examinations conducted reliably?",
    a: "Each attempt uses an immutable question snapshot, server-authoritative countdown timer, periodic answer auto-save, and automatic submission when time expires.",
  },
  {
    q: "How is academic information protected?",
    a: "All endpoints enforce JWT authentication and backend role-based access control. Passwords are hashed, and correct answers remain hidden until results are published.",
  },
];

export default function LandingPage() {
  const [activeRole, setActiveRole] = useState("faculty");
  const [openFaq, setOpenFaq] = useState(0);
  const currentRole = ROLE_TABS.find((r) => r.id === activeRole) || ROLE_TABS[0];

  return (
    <div className="bg-[#F4F7F9] text-[#172B36]">
      {/* Hero Section */}
      <section id="home" className="bg-white border-b border-[#DCE4E8]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 lg:py-24 grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
          <div className="lg:col-span-7 space-y-6">
            <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#0F766E]/10 text-[#0F766E] text-xs font-bold uppercase tracking-wider">
              <Sparkles className="w-3.5 h-3.5" /> AI-Powered Academic Assessment
            </span>
            <h1 className="font-heading text-4xl sm:text-5xl lg:text-[56px] font-extrabold text-[#172B36] leading-[1.1] tracking-tight">
              A Better Way to Examine.{" "}
              <span className="text-[#0F766E]">A Smarter Way to Evaluate.</span>
            </h1>
            <p className="text-base sm:text-lg text-[#64748B] max-w-2xl leading-relaxed">
              Transform the entire examination lifecycle with local NLP question generation, structured online assessments,
              explainable AI-assisted grading, and real-time academic analytics.
            </p>
            <div className="flex flex-wrap items-center gap-3 pt-2">
              <Link
                to="/register"
                className="h-11 px-6 rounded-lg bg-[#0F766E] text-white text-sm font-semibold inline-flex items-center gap-2 hover:bg-[#0D655E] transition-colors"
              >
                Get Started <ArrowRight className="w-4 h-4" />
              </Link>
              <a
                href="#platform"
                className="h-11 px-6 rounded-lg border border-[#DCE4E8] bg-white text-[#172B36] text-sm font-semibold inline-flex items-center gap-2 hover:bg-[#F4F7F9] transition-colors"
              >
                Explore the Platform
              </a>
            </div>
            <p className="text-xs text-[#64748B] font-medium">
              Built for institutional administrators, academic faculty, and students.
            </p>
          </div>

          <div className="lg:col-span-5">
            <div className="bg-[#F4F7F9] border border-[#DCE4E8] rounded-xl p-6 space-y-4">
              <div className="flex items-center justify-between border-b border-[#DCE4E8] pb-3">
                <div className="flex items-center gap-2">
                  <BookOpenCheck className="w-4 h-4 text-[#0F766E]" />
                  <span className="text-xs font-bold uppercase tracking-wider text-[#172B36]">Assessment Workspace</span>
                </div>
                <span className="px-2 py-0.5 rounded bg-[#0891B2]/12 text-[#0891B2] text-[11px] font-semibold">
                  Illustrative Preview
                </span>
              </div>

              <div className="bg-white border border-[#DCE4E8] rounded-lg p-4 space-y-2.5">
                <div className="flex items-center justify-between text-xs text-[#64748B]">
                  <span className="font-semibold text-[#172B36]">Question 04 • Descriptive</span>
                  <span className="font-mono text-[#0F766E] font-semibold">10 Marks</span>
                </div>
                <p className="text-sm font-medium text-[#172B36]">
                  Explain how TF-IDF vectorization and cosine similarity assist in evaluating descriptive answers.
                </p>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div className="bg-white border border-[#DCE4E8] rounded-lg p-3.5">
                  <p className="text-[11px] font-bold uppercase tracking-wider text-[#64748B]">Timer</p>
                  <p className="text-base font-bold text-[#172B36] mt-1 flex items-center gap-1.5">
                    <Clock className="w-4 h-4 text-[#0891B2]" /> Server Synced
                  </p>
                </div>
                <div className="bg-white border border-[#DCE4E8] rounded-lg p-3.5">
                  <p className="text-[11px] font-bold uppercase tracking-wider text-[#64748B]">Grading</p>
                  <p className="text-base font-bold text-[#172B36] mt-1 flex items-center gap-1.5">
                    <ShieldCheck className="w-4 h-4 text-[#0F766E]" /> Faculty Verified
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Platform Introduction & Core Features */}
      <section id="platform" className="py-16 lg:py-24 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-12">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-end">
          <div className="lg:col-span-6">
            <p className="text-xs font-bold uppercase tracking-wider text-[#0F766E]">Unified Platform</p>
            <h2 className="font-heading text-3xl sm:text-4xl font-bold text-[#172B36] mt-2">
              From Question Creation to Final Results
            </h2>
          </div>
          <div className="lg:col-span-6">
            <p className="text-sm sm:text-base text-[#64748B] leading-relaxed">
              Manage every stage of the examination lifecycle through one connected platform. Author questions, conduct
              secure online assessments, evaluate answers, and analyze student performance without fragmented tools.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {[
            { icon: Sparkles, title: "AI Question Generation", desc: "Generate topic-based candidate questions across multiple difficulty levels and formats from study materials." },
            { icon: ClipboardListIcon, title: "Online Examination Engine", desc: "Schedule, assign, and conduct assessments with immutable question snapshots and automatic submission." },
            { icon: Brain, title: "Intelligent Answer Evaluation", desc: "Deterministic objective scoring paired with TF-IDF and concept-coverage assistance for descriptive responses." },
            { icon: ShieldCheck, title: "Faculty Review & Approval", desc: "Review provisional marks, provide qualitative feedback, and approve results prior to publication." },
            { icon: BarChart3, title: "Performance Analytics", desc: "Inspect department, subject, and topic-wise performance trends across cohorts." },
            { icon: Layers, title: "Role-Based Governance", desc: "Strict separation of Administrator, Faculty, and Student permissions enforced on every API route." },
          ].map((f) => {
            const Icon = f.icon;
            return (
              <div key={f.title} className="bg-white border border-[#DCE4E8] rounded-lg p-6 hover:border-[#0F766E]/40 transition-colors">
                <div className="w-10 h-10 rounded-lg bg-[#0F766E]/10 text-[#0F766E] flex items-center justify-center mb-4">
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="text-base font-bold text-[#172B36]">{f.title}</h3>
                <p className="mt-2 text-sm text-[#64748B] leading-relaxed">{f.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* AI Assessment Section (Dark Slate-Teal) */}
      <section id="ai-assessment" className="bg-[#142D35] text-white py-16 lg:py-24">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
          <div className="lg:col-span-5 space-y-5">
            <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 text-[#38BDF8] text-xs font-bold uppercase tracking-wider">
              Explainable NLP Evaluation
            </span>
            <h2 className="font-heading text-3xl sm:text-4xl font-bold leading-tight">
              Beyond Keywords. Understanding Answers.
            </h2>
            <p className="text-sm sm:text-base text-slate-300 leading-relaxed">
              Our local NLP evaluation pipeline analyzes semantic similarity, expected concepts, and answer completeness
              to assist faculty with descriptive grading. Examiners always retain final authority over marks and feedback.
            </p>
            <ul className="space-y-2.5 text-sm text-slate-200 pt-2">
              <li className="flex items-center gap-2.5"><CheckCircle2 className="w-4 h-4 text-[#0891B2] shrink-0" /> Local Scikit-learn, NLTK & spaCy processing</li>
              <li className="flex items-center gap-2.5"><CheckCircle2 className="w-4 h-4 text-[#0891B2] shrink-0" /> Concept-by-concept coverage breakdown</li>
              <li className="flex items-center gap-2.5"><CheckCircle2 className="w-4 h-4 text-[#0891B2] shrink-0" /> Mandatory human review before result release</li>
            </ul>
          </div>

          <div className="lg:col-span-7">
            <div className="bg-white text-[#172B36] rounded-xl border border-white/15 p-6 space-y-4">
              <div className="flex items-center justify-between border-b border-[#DCE4E8] pb-3">
                <span className="text-xs font-bold uppercase tracking-wider text-[#64748B]">
                  AI-Assisted Grading Preview (Illustrative)
                </span>
                <span className="px-2.5 py-0.5 rounded bg-[#D97706]/12 text-[#D97706] text-xs font-semibold">
                  Pending Faculty Review
                </span>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
                <div className="p-3.5 rounded-lg bg-[#F4F7F9] border border-[#DCE4E8]">
                  <p className="font-bold text-[#334155] mb-1">Student Response</p>
                  <p className="text-[#64748B] leading-relaxed">
                    Supervised learning trains models on labelled input-output pairs, whereas unsupervised learning discovers clusters in unlabelled data.
                  </p>
                </div>
                <div className="p-3.5 rounded-lg bg-[#F4F7F9] border border-[#DCE4E8]">
                  <p className="font-bold text-[#334155] mb-1">Reference Answer</p>
                  <p className="text-[#64748B] leading-relaxed">
                    Supervised learning relies on labelled datasets for prediction; unsupervised learning identifies hidden structure without labels.
                  </p>
                </div>
              </div>
              <div className="flex flex-wrap items-center justify-between gap-4 pt-2 border-t border-[#DCE4E8] text-xs">
                <div className="flex items-center gap-2">
                  <span className="font-semibold text-[#64748B]">Detected Concepts:</span>
                  <span className="px-2 py-0.5 rounded bg-[#0F766E]/10 text-[#0F766E] font-semibold">Labelled Data</span>
                  <span className="px-2 py-0.5 rounded bg-[#0F766E]/10 text-[#0F766E] font-semibold">Clustering</span>
                </div>
                <div className="font-bold text-[#172B36]">
                  Provisional Score: <span className="text-[#0F766E]">8.5 / 10</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="py-16 lg:py-24 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="max-w-2xl mb-12">
          <p className="text-xs font-bold uppercase tracking-wider text-[#0F766E]">End-to-End Lifecycle</p>
          <h2 className="font-heading text-3xl sm:text-4xl font-bold text-[#172B36] mt-2">
            One Connected Examination Workflow
          </h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {WORKFLOW_STEPS.map((st) => (
            <div key={st.num} className="bg-white border border-[#DCE4E8] rounded-lg p-6">
              <span className="text-xs font-bold font-mono text-[#0891B2]">{st.num}</span>
              <h3 className="text-base font-bold text-[#172B36] mt-2">{st.title}</h3>
              <p className="mt-2 text-sm text-[#64748B] leading-relaxed">{st.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Role-Based Experience */}
      <section id="for-institutions" className="bg-white border-y border-[#DCE4E8] py-16 lg:py-24">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col md:flex-row md:items-end md:justify-between gap-6 mb-10">
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-[#0F766E]">Role-Based Portals</p>
              <h2 className="font-heading text-3xl sm:text-4xl font-bold text-[#172B36] mt-2">
                Built Around Every Academic Role
              </h2>
            </div>
            <div className="inline-flex p-1 rounded-lg bg-[#F4F7F9] border border-[#DCE4E8]">
              {ROLE_TABS.map((r) => (
                <button
                  key={r.id}
                  type="button"
                  onClick={() => setActiveRole(r.id)}
                  className={`px-4 py-2 rounded-md text-xs sm:text-sm font-semibold transition-colors ${
                    activeRole === r.id
                      ? "bg-[#0F766E] text-white"
                      : "text-[#64748B] hover:text-[#172B36]"
                  }`}
                >
                  {r.label}
                </button>
              ))}
            </div>
          </div>

          <div className="bg-[#F4F7F9] border border-[#DCE4E8] rounded-xl p-8 grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
            <div className="lg:col-span-7 space-y-4">
              <div className="inline-flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[#0891B2]">
                <Users className="w-4 h-4" /> {currentRole.label}
              </div>
              <h3 className="font-heading text-2xl font-bold text-[#172B36]">{currentRole.heading}</h3>
              <p className="text-sm sm:text-base text-[#64748B] leading-relaxed">{currentRole.desc}</p>
            </div>
            <div className="lg:col-span-5 bg-white border border-[#DCE4E8] rounded-lg p-6 space-y-3">
              {currentRole.bullets.map((b) => (
                <div key={b} className="flex items-start gap-2.5 text-sm text-[#172B36]">
                  <CheckCircle2 className="w-4 h-4 text-[#0F766E] shrink-0 mt-0.5" />
                  <span>{b}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* FAQ */}
      <section className="py-16 lg:py-24 max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center mb-10">
          <p className="text-xs font-bold uppercase tracking-wider text-[#0F766E]">Frequently Asked Questions</p>
          <h2 className="font-heading text-3xl font-bold text-[#172B36] mt-2">Platform Clarifications</h2>
        </div>
        <div className="space-y-3">
          {FAQS.map((item, idx) => {
            const isOpen = openFaq === idx;
            return (
              <div key={item.q} className="bg-white border border-[#DCE4E8] rounded-lg overflow-hidden">
                <button
                  type="button"
                  onClick={() => setOpenFaq(isOpen ? -1 : idx)}
                  className="w-full px-5 py-4 text-left flex items-center justify-between gap-4 font-semibold text-sm text-[#172B36] hover:bg-[#F4F7F9]/50"
                >
                  <span>{item.q}</span>
                  <ChevronDown className={`w-4 h-4 text-[#64748B] transition-transform ${isOpen ? "rotate-180" : ""}`} />
                </button>
                {isOpen && (
                  <div className="px-5 pb-4 text-sm text-[#64748B] leading-relaxed border-t border-[#DCE4E8]/60 pt-3">
                    {item.a}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </section>

      {/* Final CTA */}
      <section className="bg-[#0F766E] text-white py-14">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center space-y-5">
          <h2 className="font-heading text-3xl sm:text-4xl font-bold">
            Transform Your Examination Experience
          </h2>
          <p className="text-sm sm:text-base text-teal-100 max-w-2xl mx-auto">
            Bring examination authoring, online assessment, intelligent evaluation, and academic performance analytics
            together in one cohesive platform.
          </p>
          <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
            <Link
              to="/register"
              className="h-11 px-6 rounded-lg bg-white text-[#0F766E] text-sm font-semibold inline-flex items-center gap-2 hover:bg-teal-50 transition-colors"
            >
              Get Started <ArrowRight className="w-4 h-4" />
            </Link>
            <Link
              to="/login"
              className="h-11 px-6 rounded-lg border border-white/30 text-white text-sm font-semibold inline-flex items-center hover:bg-white/10 transition-colors"
            >
              Sign In
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}

function ClipboardListIcon(props) {
  return <FileText {...props} />;
}
