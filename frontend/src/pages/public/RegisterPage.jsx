import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { X } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import LandingPage from "./LandingPage";

export default function RegisterPage() {
  const { register: registerUser } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [errorMsg, setErrorMsg] = useState("");
  const { register, handleSubmit, formState: { isSubmitting } } = useForm();

  const onSubmit = async (values) => {
    setErrorMsg("");
    try {
      await registerUser(values);
      showToast("Registration successful! Please sign in.", "success");
      navigate("/login");
    } catch (err) {
      setErrorMsg(err.response?.data?.message || "Registration failed.");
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

          <h1 className="text-2xl font-bold text-[#172B36]">Create Student Account</h1>
          <p className="mt-1 text-sm text-[#64748B]">Fill in your details below.</p>

          {errorMsg && (
            <div className="mt-4 p-3 rounded-lg bg-[#DC2626]/10 border border-[#DC2626]/30 text-xs text-[#DC2626] font-medium">
              {errorMsg}
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-4">
            <div>
              <label className="ui-label">Full Name</label>
              <input type="text" required {...register("fullName")} placeholder="Aarav Patel" className="ui-input" />
            </div>
            <div>
              <label className="ui-label">Email Address</label>
              <input type="email" required {...register("email")} placeholder="student@examai.edu" className="ui-input" />
            </div>
            <div>
              <label className="ui-label">Registration Number (Optional)</label>
              <input type="text" {...register("registrationNumber")} placeholder="CSE2026099" className="ui-input" />
            </div>
            <div>
              <label className="ui-label">Password</label>
              <input type="password" required {...register("password")} placeholder="Min 8 chars, upper, lower & digit" className="ui-input" />
            </div>
            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full h-[42px] rounded-lg bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E] disabled:opacity-50 transition-colors"
            >
              {isSubmitting ? "Creating Account..." : "Create Account"}
            </button>
          </form>

          <p className="mt-6 text-center text-xs text-[#64748B]">
            Already registered?{" "}
            <Link to="/login" className="text-[#0F766E] font-semibold hover:underline">
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
