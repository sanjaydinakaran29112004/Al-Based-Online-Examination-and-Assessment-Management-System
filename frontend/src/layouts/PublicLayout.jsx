import React, { useState } from "react";
import { Link, Outlet, useLocation, useNavigate } from "react-router-dom";
import { BookOpenCheck, Menu, X, ArrowRight } from "lucide-react";
import { BRANDING } from "../config/branding";
import { useAuth } from "../context/AuthContext";

const NAV_ITEMS = [
  { label: "Home", id: "home" },
  { label: "Platform", id: "platform" },
  { label: "AI Assessment", id: "ai-assessment" },
  { label: "How It Works", id: "how-it-works" },
  { label: "For Institutions", id: "for-institutions" },
];

export default function PublicLayout() {
  const { user } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [mobileMenu, setMobileMenu] = useState(false);
  const [activeSection, setActiveSection] = useState("home");
  const dashboardPath = user ? `/${user.role}/dashboard` : "/login";

  const handleNavClick = (id) => {
    setActiveSection(id);
    setMobileMenu(false);
    if (location.pathname !== "/") {
      navigate(`/#${id}`);
      setTimeout(() => {
        document.getElementById(id)?.scrollIntoView({ behavior: "smooth" });
      }, 120);
    } else {
      document.getElementById(id)?.scrollIntoView({ behavior: "smooth" });
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#F4F7F9] text-[#172B36]">
      <header className="sticky top-0 z-30 w-full bg-white/95 backdrop-blur border-b border-[#DCE4E8]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
          <Link to="/" onClick={() => handleNavClick("home")} className="flex items-center gap-2.5 shrink-0">
            <div className="w-9 h-9 rounded-lg bg-[#0F766E] flex items-center justify-center text-white">
              <BookOpenCheck className="w-5 h-5" />
            </div>
            <div className="leading-tight">
              <span className="font-heading font-bold text-base tracking-tight text-[#172B36] block">
                {BRANDING.appName}
              </span>
              <span className="text-[10px] font-semibold uppercase tracking-wider text-[#64748B] block">
                Assessment Platform
              </span>
            </div>
          </Link>

          <nav aria-label="Primary" className="hidden lg:flex items-center gap-7">
            {NAV_ITEMS.map((item) => {
              const isActive = location.pathname === "/" && activeSection === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => handleNavClick(item.id)}
                  className={`text-sm font-medium transition-colors py-1 border-b-2 ${
                    isActive
                      ? "text-[#0F766E] font-semibold border-[#0F766E]"
                      : "text-[#64748B] border-transparent hover:text-[#172B36]"
                  }`}
                >
                  {item.label}
                </button>
              );
            })}
          </nav>

          <div className="hidden lg:flex items-center gap-3 shrink-0">
            {user ? (
              <Link
                to={dashboardPath}
                className="inline-flex items-center gap-2 h-10 px-4 rounded-lg bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E] transition-colors"
              >
                Open Dashboard <ArrowRight className="w-4 h-4" />
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="h-10 px-3.5 inline-flex items-center text-sm font-semibold text-[#334155] hover:text-[#0F766E] transition-colors"
                >
                  Sign In
                </Link>
                <Link
                  to="/register"
                  className="inline-flex items-center gap-2 h-10 px-4 rounded-lg bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E] transition-colors"
                >
                  Get Started <ArrowRight className="w-4 h-4" />
                </Link>
              </>
            )}
          </div>

          <button
            onClick={() => setMobileMenu(!mobileMenu)}
            className="lg:hidden p-2 rounded-lg text-[#172B36] hover:bg-[#F4F7F9] border border-[#DCE4E8]"
            aria-label="Toggle navigation"
          >
            {mobileMenu ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>

        {mobileMenu && (
          <div className="lg:hidden border-t border-[#DCE4E8] bg-white px-4 py-4 space-y-1.5">
            {NAV_ITEMS.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => handleNavClick(item.id)}
                className="w-full text-left px-3 py-2.5 rounded-lg text-sm font-medium text-[#172B36] hover:bg-[#F4F7F9]"
              >
                {item.label}
              </button>
            ))}
            <div className="pt-3 mt-2 border-t border-[#DCE4E8] flex flex-col gap-2">
              {user ? (
                <Link
                  to={dashboardPath}
                  onClick={() => setMobileMenu(false)}
                  className="h-10 px-4 rounded-lg bg-[#0F766E] text-white text-sm font-semibold flex items-center justify-center"
                >
                  Open Dashboard
                </Link>
              ) : (
                <>
                  <Link
                    to="/login"
                    onClick={() => setMobileMenu(false)}
                    className="h-10 px-4 rounded-lg border border-[#DCE4E8] text-sm font-semibold flex items-center justify-center text-[#172B36]"
                  >
                    Sign In
                  </Link>
                  <Link
                    to="/register"
                    onClick={() => setMobileMenu(false)}
                    className="h-10 inline-flex items-center justify-center gap-2 px-4 rounded-lg bg-[#0F766E] text-white text-sm font-semibold"
                  >
                    Get Started <ArrowRight className="w-4 h-4" />
                  </Link>
                </>
              )}
            </div>
          </div>
        )}
      </header>

      <main className="flex-1">
        <Outlet />
      </main>

      <footer className="bg-[#142D35] text-slate-300 border-t border-[#142D35]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-10">
          <div>
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-lg bg-[#0F766E] flex items-center justify-center text-white">
                <BookOpenCheck className="w-4 h-4" />
              </div>
              <span className="font-heading font-bold text-white text-base">{BRANDING.appName}</span>
            </div>
            <p className="text-xs text-slate-400 mt-3 leading-relaxed">
              {BRANDING.academicTitle}. Enterprise-grade examination workflows, NLP question authoring, and transparent evaluation.
            </p>
          </div>

          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-white mb-3">Platform</h3>
            <ul className="space-y-2 text-sm">
              <li><button type="button" onClick={() => handleNavClick("platform")} className="hover:text-white transition-colors">Examination Management</button></li>
              <li><button type="button" onClick={() => handleNavClick("ai-assessment")} className="hover:text-white transition-colors">AI Question Generation</button></li>
              <li><button type="button" onClick={() => handleNavClick("ai-assessment")} className="hover:text-white transition-colors">Intelligent Evaluation</button></li>
              <li><button type="button" onClick={() => handleNavClick("platform")} className="hover:text-white transition-colors">Performance Analytics</button></li>
            </ul>
          </div>

          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-white mb-3">Portals</h3>
            <ul className="space-y-2 text-sm">
              <li><button type="button" onClick={() => handleNavClick("for-institutions")} className="hover:text-white transition-colors">Administrators</button></li>
              <li><button type="button" onClick={() => handleNavClick("for-institutions")} className="hover:text-white transition-colors">Faculty</button></li>
              <li><button type="button" onClick={() => handleNavClick("for-institutions")} className="hover:text-white transition-colors">Students</button></li>
            </ul>
          </div>

          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-white mb-3">Resources</h3>
            <ul className="space-y-2 text-sm">
              <li><Link to="/about" className="hover:text-white transition-colors">About</Link></li>
              <li><Link to="/how-it-works" className="hover:text-white transition-colors">How It Works</Link></li>
              <li><Link to="/contact" className="hover:text-white transition-colors">Contact</Link></li>
              <li><Link to="/privacy" className="hover:text-white transition-colors">Privacy Policy</Link></li>
              <li><Link to="/terms" className="hover:text-white transition-colors">Terms of Service</Link></li>
            </ul>
          </div>
        </div>

        <div className="border-t border-white/10 py-5 px-4 text-center text-xs text-slate-400">
          © {new Date().getFullYear()} {BRANDING.appName} – {BRANDING.academicTitle}. All rights reserved.
        </div>
      </footer>
    </div>
  );
}
