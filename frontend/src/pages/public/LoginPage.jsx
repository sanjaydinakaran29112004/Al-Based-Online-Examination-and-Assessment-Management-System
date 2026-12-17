import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { X } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { BRANDING } from "../../config/branding";
import LandingPage from "./LandingPage";

const DEMO_ACCOUNTS = [
  { role: "Admin", email: "admin@examai.edu", password: "Admin@123456" },
  { role: "Faculty", email: "ananya.faculty@examai.edu", password: "Faculty@123" },
  { role: "Student", email: "student1@examai.edu", password: "Student@123" },
];

export default function LoginPage() {
  const { login } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [errorMsg, setErrorMsg] = useState("");
  const { register, handleSubmit, setValue, formState: { isSubmitting } } = useForm();

  const onSubmit = async (values) => {
    setErrorMsg("");
    try {
      const user = await login(values.email, values.password);
      showToast(`Welcome back, ${user.fullName}`, "success");
      navigate(`/${user.role}/dashboard`);
    } catch (err) {
      setErrorMsg(err.response?.data?.message || "Invalid email or password.");
    }
  };

  return (
    <div className="relative min-h-screen overflow-hidden">
      <div aria-hidden="true" className="pointer-events-none select-none max-h-screen overflow-hidden">
        <LandingPage />
      </div>

      <div
        onClick={() => navigate("/")}
        className="fixed inset-0 z-40 bg-[#142D35]/45 backdrop-blur-[3px] flex items-center justify-center px-4 py-8 overflow-y-auto"
      >
        <div
          onClick={(e) => e.stopPropagation()}
          className="relative bg-white/95 backdrop-blur-md border border-[#DCE4E8] rounded-xl p-8 sm:p-10 max-w-md w-full shadow-xl"
        >
          <button
            type="button"
            onClick={() => navigate("/")}
            aria-label="Close"
            className="absolute top-4 right-4 p-1.5 rounded-lg text-[#64748B] hover:text-[#172B36] hover:bg-[#F4F7F9]"
          >
            <X className="w-4 h-4" />
          </button>

          <h1 className="text-2xl font-bold text-[#172B36]">Sign in to {BRANDING.appName}</h1>
          <p className="mt-1 text-sm text-[#64748B]">Enter your credentials to continue.</p>

          {errorMsg && (
            <div className="mt-4 p-3 rounded-lg bg-[#DC2626]/10 border border-[#DC2626]/30 text-xs text-[#DC2626] font-medium">
              {errorMsg}
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-4">
            <div>
              <label className="ui-label">Email Address</label>
              <input type="email" required {...register("email")} placeholder="you@examai.edu" className="ui-input" />
            </div>
            <div>
              <div className="flex items-center justify-between mb-2">
                <label className="text-[13px] font-semibold text-[#334155]">Password</label>
                <Link to="/forgot-password" className="text-xs font-semibold text-[#0F766E] hover:underline">
                  Forgot password?
                </Link>
              </div>
              <input type="password" required {...register("password")} placeholder="••••••••" className="ui-input" />
            </div>
            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full h-[42px] rounded-lg bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E] disabled:opacity-50 transition-colors"
            >
              {isSubmitting ? "Signing in..." : "Sign In"}
            </button>
          </form>

          <div className="mt-6 pt-5 border-t border-[#DCE4E8]">
            <p className="text-[11px] font-bold uppercase tracking-wider text-[#64748B] mb-2.5">Quick Demo Login</p>
            <div className="grid grid-cols-3 gap-2">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.role}
                  type="button"
                  disabled={isSubmitting}
                  onClick={() => {
                    setValue("email", acc.email);
                    setValue("password", acc.password);
                    onSubmit({ email: acc.email, password: acc.password });
                  }}
                  className="p-2 rounded-lg border border-[#DCE4E8] bg-[#F4F7F9] hover:bg-[#0F766E] hover:text-white hover:border-[#0F766E] text-left transition-colors group"
                >
                  <div className="text-xs font-bold">{acc.role}</div>
                  <div className="text-[10px] text-[#64748B] group-hover:text-white/80 truncate">{acc.email}</div>
                  <div className="text-[10px] font-mono text-[#64748B] group-hover:text-white/80">{acc.password}</div>
                </button>
              ))}
            </div>
          </div>

          <p className="mt-5 text-center text-xs text-[#64748B]">
            New student?{" "}
            <Link to="/register" className="text-[#0F766E] font-semibold hover:underline">
              Create a student account
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
