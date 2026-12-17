import React from "react";
import { Link, Outlet } from "react-router-dom";
import { GraduationCap } from "lucide-react";
import { BRANDING } from "../config/branding";
import { useAuth } from "../context/AuthContext";

export default function PublicLayout() {
  const { user } = useAuth();
  const dashboardPath = user ? `/${user.role}/dashboard` : "/login";

  return (
    <div className="min-h-screen flex flex-col bg-[#F8FAFC] text-[#0F172A]">
      <header className="sticky top-0 z-30 bg-white/95 backdrop-blur border-b border-[#E2E8F0]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-lg bg-[#2563EB] flex items-center justify-center text-white">
              <GraduationCap className="w-5 h-5" />
            </div>
            <div>
              <span className="font-bold text-lg tracking-tight text-[#0F172A]">{BRANDING.appName}</span>
            </div>
          </Link>

          <nav className="hidden md:flex items-center gap-6 text-sm font-medium text-[#64748B]">
            <Link to="/features" className="hover:text-[#0F172A]">Features</Link>
            <Link to="/how-it-works" className="hover:text-[#0F172A]">How It Works</Link>
            <Link to="/about" className="hover:text-[#0F172A]">About Project</Link>
          </nav>

          <div className="flex items-center gap-3">
            {user ? (
              <Link
                to={dashboardPath}
                className="px-4 py-2 rounded-lg bg-[#2563EB] text-white text-sm font-medium hover:bg-blue-700"
              >
                Go to Dashboard
              </Link>
            ) : (
              <>
                <Link to="/login" className="px-3 py-2 text-sm font-medium text-[#0F172A] hover:text-[#2563EB]">
                  Sign In
                </Link>
                <Link
                  to="/register"
                  className="px-4 py-2 rounded-lg bg-[#2563EB] text-white text-sm font-medium hover:bg-blue-700"
                >
                  Student Register
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <main className="flex-1">
        <Outlet />
      </main>

      <footer className="bg-[#0F172A] text-slate-300 py-10 mt-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col md:flex-row justify-between gap-6">
          <div>
            <p className="font-bold text-white text-base">{BRANDING.fullProductName}</p>
            <p className="text-xs text-slate-400 mt-1">{BRANDING.academicTitle}</p>
            <p className="text-xs text-slate-400 mt-1">{BRANDING.tagline}</p>
          </div>
          <div className="flex flex-wrap gap-6 text-sm">
            <Link to="/features" className="hover:text-white">Features</Link>
            <Link to="/how-it-works" className="hover:text-white">How It Works</Link>
            <Link to="/about" className="hover:text-white">About</Link>
            <Link to="/privacy" className="hover:text-white">Privacy Policy</Link>
            <Link to="/terms" className="hover:text-white">Terms of Use</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
