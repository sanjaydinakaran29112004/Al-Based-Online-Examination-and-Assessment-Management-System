import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { BRANDING } from "../../config/branding";

export default function LoginPage() {
  const { login } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [errorMsg, setErrorMsg] = useState("");
  const { register, handleSubmit, formState: { isSubmitting } } = useForm();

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
    <div className="min-h-[80vh] flex items-center justify-center px-4 py-12">
      <div className="bg-white border border-[#E2E8F0] rounded-2xl p-8 max-w-md w-full shadow-sm">
        <h1 className="text-2xl font-bold text-[#0F172A]">Sign in to {BRANDING.appName}</h1>
        <p className="mt-1 text-sm text-[#64748B]">Access your Student, Faculty, or Admin portal.</p>

        {errorMsg && (
          <div className="mt-4 p-3 rounded-lg bg-red-50 border border-red-200 text-xs text-red-700 font-medium">
            {errorMsg}
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-4">
          <div>
            <label className="block text-xs font-semibold text-[#0F172A] mb-1">Email Address</label>
            <input
              type="email"
              required
              {...register("email")}
              placeholder="you@examai.edu"
              className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg focus:outline-none focus:ring-2 focus:ring-[#2563EB]/20 focus:border-[#2563EB]"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-[#0F172A] mb-1">Password</label>
            <input
              type="password"
              required
              {...register("password")}
              placeholder="••••••••"
              className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg focus:outline-none focus:ring-2 focus:ring-[#2563EB]/20 focus:border-[#2563EB]"
            />
          </div>
          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full py-2.5 rounded-lg bg-[#2563EB] text-white text-sm font-semibold hover:bg-blue-700 disabled:opacity-50"
          >
            {isSubmitting ? "Signing in..." : "Sign In"}
          </button>
        </form>

        <p className="mt-6 text-center text-xs text-[#64748B]">
          New student?{" "}
          <Link to="/register" className="text-[#2563EB] font-semibold hover:underline">
            Create a student account
          </Link>
        </p>
      </div>
    </div>
  );
}
