import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import { describe, it, expect, vi } from "vitest";
import LandingPage from "../src/pages/public/LandingPage";
import LoginPage from "../src/pages/public/LoginPage";
import ProtectedRoute from "../src/routes/ProtectedRoute";
import { AuthProvider } from "../src/context/AuthContext";
import { ToastProvider } from "../src/context/ToastContext";

vi.mock("../src/services/api", () => ({
  default: {
    get: vi.fn().mockRejectedValue(new Error("Unauthenticated")),
    post: vi.fn(),
  },
}));

describe("ExamAI Frontend Components", () => {
  it("renders the LandingPage with official branding, Tech Overview, and FAQ", () => {
    render(
      <MemoryRouter>
        <LandingPage />
      </MemoryRouter>
    );
    expect(screen.getByText(/ExamAI – Intelligent Examination and Assessment Platform/i)).toBeInTheDocument();
    expect(screen.getByText(/Technology Overview/i)).toBeInTheDocument();
    expect(screen.getByText(/Frequently Asked Questions/i)).toBeInTheDocument();
  });

  it("renders the LoginPage form inputs", async () => {
    render(
      <AuthProvider>
        <ToastProvider>
          <MemoryRouter>
            <LoginPage />
          </MemoryRouter>
        </ToastProvider>
      </AuthProvider>
    );
    await waitFor(() => {
      expect(screen.getByText(/Sign in to ExamAI/i)).toBeInTheDocument();
    });
    expect(screen.getByPlaceholderText(/you@examai\.edu/i)).toBeInTheDocument();
  });

  it("redirects unauthenticated users from ProtectedRoute to /login", async () => {
    render(
      <AuthProvider>
        <MemoryRouter initialEntries={["/student/dashboard"]}>
          <Routes>
            <Route path="/login" element={<div>Login Redirected</div>} />
            <Route
              path="/student/dashboard"
              element={
                <ProtectedRoute allowedRoles={["student"]}>
                  <div>Protected Student Content</div>
                </ProtectedRoute>
              }
            />
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    );
    await waitFor(() => {
      expect(screen.getByText("Login Redirected")).toBeInTheDocument();
    });
  });
});
