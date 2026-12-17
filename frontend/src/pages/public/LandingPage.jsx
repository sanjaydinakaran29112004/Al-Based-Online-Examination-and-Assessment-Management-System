import React from "react";
import { Link } from "react-router-dom";
import { Brain, ShieldCheck, BarChart3, Sparkles, Clock, FileCheck2, ArrowRight } from "lucide-react";
import { BRANDING } from "../../config/branding";

export default function LandingPage() {
  return (
    <div>
      {/* Hero */}
      <section className="bg-white border-b border-[#E2E8F0]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20 lg:py-24 text-center">
          <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-50 text-[#2563EB] text-xs font-semibold border border-blue-100">
            <Sparkles className="w-3.5 h-3.5" />
            {BRANDING.academicTitle}
          </span>
          <h1 className="mt-6 text-4xl sm:text-5xl font-extrabold text-[#0F172A] tracking-tight max-w-4xl mx-auto leading-tight">
            {BRANDING.fullProductName}
          </h1>
          <p className="mt-4 text-lg text-[#64748B] max-w-2xl mx-auto">
            {BRANDING.tagline} A secure, explainable, open-source platform combining NLP-based question generation,
            ML difficulty prediction, server-authoritative online examinations, and faculty-reviewed automated assessment.
          </p>
          <div className="mt-8 flex flex-wrap justify-center gap-4">
            <Link
              to="/login"
              className="inline-flex items-center gap-2 px-6 py-3 rounded-lg bg-[#2563EB] text-white font-semibold text-sm hover:bg-blue-700 shadow-sm"
            >
              Sign In to Portal <ArrowRight className="w-4 h-4" />
            </Link>
            <Link
              to="/how-it-works"
              className="inline-flex items-center gap-2 px-6 py-3 rounded-lg bg-white text-[#0F172A] font-semibold text-sm border border-[#E2E8F0] hover:bg-slate-50"
            >
              Explore Architecture
            </Link>
          </div>
        </div>
      </section>

      {/* Core Capabilities */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <div className="text-center mb-12">
          <h2 className="text-2xl sm:text-3xl font-bold text-[#0F172A]">Enterprise Assessment Capabilities</h2>
          <p className="mt-2 text-sm text-[#64748B]">Built with local open-source NLP & Machine Learning — no paid LLM APIs required.</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {[
            {
              icon: Sparkles,
              title: "NLP Question Generation",
              desc: "Extracts key concepts and entities from TXT, PDF, and DOCX materials using NLTK, spaCy, and TF-IDF templates. All candidates require faculty review.",
            },
            {
              icon: Brain,
              title: "Explainable Descriptive Scoring",
              desc: "Evaluates descriptive answers using TF-IDF lexical similarity, concept coverage, negation detection, and rubric alignment with mandatory human review.",
            },
            {
              icon: Clock,
              title: "Server-Authoritative Exam Engine",
              desc: "UTC server deadlines, debounced answer auto-save, browser refresh recovery, stable question/option shuffling, and idempotent submission.",
            },
            {
              icon: FileCheck2,
              title: "Random Forest Difficulty Prediction",
              desc: "Supervised Scikit-learn Random Forest classifier with Joblib persistence and transparent rule-based fallback when labeled data is unavailable.",
            },
            {
              icon: BarChart3,
              title: "Performance Analytics & Practice",
              desc: "Topic-wise accuracy tracking, rule-based adaptive practice assessments, and explainable learning recommendations.",
            },
            {
              icon: ShieldCheck,
              title: "RBAC & Privacy-First Monitoring",
              desc: "Strict Admin, Faculty, and Student role isolation, HttpOnly JWT cookies, audit logs, and non-invasive activity indicators.",
            },
          ].map((f) => {
            const Icon = f.icon;
            return (
              <div key={f.title} className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm">
                <div className="w-10 h-10 rounded-lg bg-blue-50 text-[#2563EB] flex items-center justify-center mb-4">
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="text-base font-bold text-[#0F172A]">{f.title}</h3>
                <p className="mt-2 text-sm text-[#64748B] leading-relaxed">{f.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Technology Overview & FAQ */}
      <section className="bg-white border-t border-[#E2E8F0] py-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid grid-cols-1 lg:grid-cols-2 gap-12">
          <div>
            <h2 className="text-2xl font-bold text-[#0F172A]">Technology Overview</h2>
            <p className="mt-2 text-sm text-[#64748B]">Built exclusively with free, open-source technologies:</p>
            <ul className="mt-4 space-y-2 text-sm text-[#0F172A] list-disc pl-5">
              <li><strong>Frontend:</strong> React 18, Vite, Tailwind CSS, Recharts, Axios, React Hook Form</li>
              <li><strong>Backend:</strong> Python FastAPI + Uvicorn REST API, PyJWT, Pydantic, OpenAPI (/docs & /redoc)</li>
              <li><strong>Database:</strong> MongoDB (PyMongo) with atomic updates and TTL token revocation</li>
              <li><strong>AI & NLP:</strong> Scikit-learn Random Forest (Joblib), NLTK, spaCy, TF-IDF, Cosine Similarity</li>
              <li><strong>Reporting:</strong> ReportLab PDF scorecards, OpenPyXL Excel workbooks, CSV exports</li>
            </ul>
          </div>

          <div>
            <h2 className="text-2xl font-bold text-[#0F172A]">Frequently Asked Questions</h2>
            <div className="mt-4 space-y-4 text-sm">
              <div className="p-4 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0]">
                <p className="font-bold text-[#0F172A]">Does ExamAI use paid LLM APIs?</p>
                <p className="mt-1 text-[#64748B]">No. All NLP question generation, TF-IDF similarity scoring, and Random Forest difficulty predictions run locally.</p>
              </div>
              <div className="p-4 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0]">
                <p className="font-bold text-[#0F172A]">Are AI-generated grades published automatically?</p>
                <p className="mt-1 text-[#64748B]">No. Descriptive AI scores remain provisional until reviewed and finalized by faculty.</p>
              </div>
              <div className="p-4 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0]">
                <p className="font-bold text-[#0F172A]">What happens if a student refreshes during an exam?</p>
                <p className="mt-1 text-[#64748B]">Saved answers and the original server-authoritative deadline are restored automatically.</p>
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
