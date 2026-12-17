import React from "react";
import { Link } from "react-router-dom";
import { BRANDING } from "../../config/branding";

export function FeaturesPage() {
  const portals = [
    {
      role: "Administrator Portal",
      items: [
        "Manage departments, academic years, semesters, courses, subjects, and batches",
        "Manage student & faculty accounts including CSV/Excel bulk student import",
        "Monitor system health, MongoDB connectivity, AI model registry, and audit logs",
        "Export administrative CSV reports",
      ],
    },
    {
      role: "Faculty / Examiner Portal",
      items: [
        "Build centralized question banks (7 question types) with CSV/Excel import & export",
        "Generate candidate questions from learning materials using local NLP",
        "Create, schedule, and assign examinations with immutable question snapshots",
        "Review AI-assisted descriptive scores, perform manual grading, and publish results",
      ],
    },
    {
      role: "Student Portal",
      items: [
        "Attend examinations with server-authoritative timer and answer auto-save",
        "View published results, permitted answer explanations, and PDF scorecards",
        "Practice with rule-based adaptive difficulty and view personalized recommendations",
        "Submit feedback or revaluation requests and track resolution status",
      ],
    },
  ];

  return (
    <div className="max-w-5xl mx-auto px-4 py-14">
      <h1 className="text-3xl font-bold text-[#0F172A]">Platform Features</h1>
      <p className="mt-2 text-sm text-[#64748B]">{BRANDING.fullProductName}</p>
      <div className="mt-8 grid grid-cols-1 md:grid-cols-3 gap-6">
        {portals.map((p) => (
          <div key={p.role} className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm">
            <h2 className="text-lg font-bold text-[#0F172A] mb-3">{p.role}</h2>
            <ul className="space-y-2 text-sm text-[#64748B] list-disc pl-4">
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
    { step: "1. Academic Setup", desc: "Administrators configure departments, courses, semesters, subjects, batches, and user accounts." },
    { step: "2. Question Bank & NLP", desc: "Faculty create questions or upload study material for NLP-based template generation, then review and approve." },
    { step: "3. Examination Engine", desc: "Faculty publish examinations with immutable question snapshots; students attend with server-side deadlines and auto-save." },
    { step: "4. Explainable Evaluation", desc: "Objective questions are graded deterministically; descriptive answers receive provisional TF-IDF + concept coverage scores for faculty review." },
    { step: "5. Analytics & Practice", desc: "Published results feed topic-wise analytics, explainable recommendations, and adaptive practice." },
  ];

  return (
    <div className="max-w-4xl mx-auto px-4 py-14">
      <h1 className="text-3xl font-bold text-[#0F172A]">How ExamAI Works</h1>
      <div className="mt-8 space-y-4">
        {steps.map((s) => (
          <div key={s.step} className="bg-white border border-[#E2E8F0] rounded-xl p-5 shadow-sm">
            <h2 className="text-base font-bold text-[#2563EB]">{s.step}</h2>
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
      <h1 className="text-3xl font-bold text-[#0F172A]">About the Project</h1>
      <div className="mt-6 bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm space-y-4 text-sm text-[#64748B] leading-relaxed">
        <p><strong className="text-[#0F172A]">Academic Title:</strong> {BRANDING.academicTitle}</p>
        <p><strong className="text-[#0F172A]">Platform Name:</strong> {BRANDING.fullProductName}</p>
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

export function PrivacyPage() {
  return (
    <div className="max-w-4xl mx-auto px-4 py-14">
      <h1 className="text-3xl font-bold text-[#0F172A]">Privacy Policy</h1>
      <div className="mt-6 bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm space-y-3 text-sm text-[#64748B]">
        <p>ExamAI collects only essential academic and examination data required to conduct assessments and generate analytics.</p>
        <p>Examination integrity indicators (such as page visibility and network status events) are used solely as review indicators for faculty and never for automated misconduct penalties or biometric/webcam surveillance.</p>
      </div>
    </div>
  );
}

export function TermsPage() {
  return (
    <div className="max-w-4xl mx-auto px-4 py-14">
      <h1 className="text-3xl font-bold text-[#0F172A]">Terms of Use</h1>
      <div className="mt-6 bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm space-y-3 text-sm text-[#64748B]">
        <p>Users must access only their authorized academic resources. Automated scraping, sharing examination keys, or attempting unauthorized access is prohibited.</p>
      </div>
    </div>
  );
}

export function UnauthorizedPage() {
  return (
    <div className="min-h-[70vh] flex flex-col items-center justify-center px-4 text-center">
      <h1 className="text-3xl font-bold text-[#0F172A]">403 – Unauthorized</h1>
      <p className="mt-2 text-sm text-[#64748B]">You do not have permission to access this page.</p>
      <Link to="/" className="mt-5 px-4 py-2 bg-[#2563EB] text-white rounded-lg text-sm font-medium">Return Home</Link>
    </div>
  );
}

export function NotFoundPage() {
  return (
    <div className="min-h-[70vh] flex flex-col items-center justify-center px-4 text-center">
      <h1 className="text-3xl font-bold text-[#0F172A]">404 – Page Not Found</h1>
      <p className="mt-2 text-sm text-[#64748B]">The page you requested does not exist.</p>
      <Link to="/" className="mt-5 px-4 py-2 bg-[#2563EB] text-white rounded-lg text-sm font-medium">Return Home</Link>
    </div>
  );
}
