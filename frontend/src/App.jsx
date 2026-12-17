import React from "react";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider } from "./context/AuthContext";
import { ToastProvider } from "./context/ToastContext";
import ErrorBoundary from "./components/common/ErrorBoundary";
import ProtectedRoute from "./routes/ProtectedRoute";
import PublicLayout from "./layouts/PublicLayout";
import PortalLayout from "./layouts/PortalLayout";

import LandingPage from "./pages/public/LandingPage";
import LoginPage from "./pages/public/LoginPage";
import RegisterPage from "./pages/public/RegisterPage";
import {
  FeaturesPage, HowItWorksPage, AboutPage, ContactPage, PrivacyPage, TermsPage, ForgotPasswordPage, ResetPasswordPage, UnauthorizedPage, NotFoundPage,
} from "./pages/public/PublicInfoPages";

import StudentDashboard from "./pages/student/StudentDashboard";
import StudentExaminations from "./pages/student/StudentExaminations";
import ExamInstructions from "./pages/student/ExamInstructions";
import ExamInterface from "./pages/student/ExamInterface";
import { StudentResults, ResultDetail } from "./pages/student/StudentResults";
import StudentPerformance from "./pages/student/StudentPerformance";
import AdaptivePractice from "./pages/student/AdaptivePractice";
import {
  StudentRecommendations, StudentReports, StudentFeedback, StudentNotifications, ProfilePage,
} from "./pages/student/StudentOtherPages";

import FacultyDashboard from "./pages/faculty/FacultyDashboard";
import QuestionBank from "./pages/faculty/QuestionBank";
import AIQuestionGenerator from "./pages/faculty/AIQuestionGenerator";
import { FacultyExaminations, CreateExamination, FacultyExaminationDetail } from "./pages/faculty/FacultyExaminations";
import { FacultyEvaluations, AttemptEvaluationWorkspace } from "./pages/faculty/FacultyEvaluations";
import {
  FacultySubjects, FacultyStudents, FacultySchedule, FacultyResults,
  FacultyAnalytics, FacultyIntegrityReview, FacultyFeedbackReview, FacultyReports,
} from "./pages/faculty/FacultyOtherPages";

import AdminDashboard from "./pages/admin/AdminDashboard";
import {
  AdminDepartments, AdminAcademicYears,
  AdminSubjects, AdminBatches, AdminEnrollments,
} from "./pages/admin/AdminAcademicPages";
import { AdminStudents, AdminFaculty } from "./pages/admin/AdminUserPages";
import {
  AdminExaminations, AdminResults, AdminAnalytics, AdminAIModels,
  AdminReports, AdminAuditLogs, AdminSystemHealth, AdminSettings,
} from "./pages/admin/AdminSystemPages";

const queryClient = new QueryClient({
  defaultOptions: { queries: { refetchOnWindowFocus: false, retry: 1 } },
});

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
    <ErrorBoundary>
      <AuthProvider>
        <ToastProvider>
          <BrowserRouter>
            <Routes>
              {/* Standalone Auth Pages (No Navbar / Footer) */}
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />

              {/* Public Routes */}
              <Route element={<PublicLayout />}>
                <Route path="/" element={<LandingPage />} />
                <Route path="/features" element={<FeaturesPage />} />
                <Route path="/how-it-works" element={<HowItWorksPage />} />
                <Route path="/about" element={<AboutPage />} />
                <Route path="/contact" element={<ContactPage />} />
                <Route path="/forgot-password" element={<ForgotPasswordPage />} />
                <Route path="/reset-password" element={<ResetPasswordPage />} />
                <Route path="/privacy" element={<PrivacyPage />} />
                <Route path="/terms" element={<TermsPage />} />
                <Route path="/unauthorized" element={<UnauthorizedPage />} />
              </Route>

              {/* Distraction-free Examination Interface */}
              <Route
                path="/student/attempts/:id"
                element={
                  <ProtectedRoute allowedRoles={["student"]}>
                    <ExamInterface />
                  </ProtectedRoute>
                }
              />

              {/* Student Portal */}
              <Route
                path="/student"
                element={
                  <ProtectedRoute allowedRoles={["student"]}>
                    <PortalLayout />
                  </ProtectedRoute>
                }
              >
                <Route path="dashboard" element={<StudentDashboard />} />
                <Route path="examinations" element={<StudentExaminations />} />
                <Route path="examinations/:id/instructions" element={<ExamInstructions />} />
                <Route path="results" element={<StudentResults />} />
                <Route path="results/:id" element={<ResultDetail />} />
                <Route path="performance" element={<StudentPerformance />} />
                <Route path="practice" element={<AdaptivePractice />} />
                <Route path="recommendations" element={<StudentRecommendations />} />
                <Route path="reports" element={<StudentReports />} />
                <Route path="feedback" element={<StudentFeedback />} />
                <Route path="notifications" element={<StudentNotifications />} />
                <Route path="profile" element={<ProfilePage />} />
              </Route>

              {/* Faculty Portal */}
              <Route
                path="/faculty"
                element={
                  <ProtectedRoute allowedRoles={["faculty", "admin"]}>
                    <PortalLayout />
                  </ProtectedRoute>
                }
              >
                <Route path="dashboard" element={<FacultyDashboard />} />
                <Route path="subjects" element={<FacultySubjects />} />
                <Route path="students" element={<FacultyStudents />} />
                <Route path="question-bank" element={<QuestionBank />} />
                <Route path="ai-question-generator" element={<AIQuestionGenerator />} />
                <Route path="examinations" element={<FacultyExaminations />} />
                <Route path="examinations/create" element={<CreateExamination />} />
                <Route path="examinations/:id" element={<FacultyExaminationDetail />} />
                <Route path="schedule" element={<FacultySchedule />} />
                <Route path="evaluations" element={<FacultyEvaluations />} />
                <Route path="evaluations/:attemptId" element={<AttemptEvaluationWorkspace />} />
                <Route path="results" element={<FacultyResults />} />
                <Route path="analytics" element={<FacultyAnalytics />} />
                <Route path="integrity-review" element={<FacultyIntegrityReview />} />
                <Route path="feedback" element={<FacultyFeedbackReview />} />
                <Route path="reports" element={<FacultyReports />} />
                <Route path="profile" element={<ProfilePage />} />
              </Route>

              {/* Admin Portal */}
              <Route
                path="/admin"
                element={
                  <ProtectedRoute allowedRoles={["admin"]}>
                    <PortalLayout />
                  </ProtectedRoute>
                }
              >
                <Route path="dashboard" element={<AdminDashboard />} />
                <Route path="students" element={<AdminStudents />} />
                <Route path="faculty" element={<AdminFaculty />} />
                <Route path="departments" element={<AdminDepartments />} />
                <Route path="academic-years" element={<AdminAcademicYears />} />
                <Route path="subjects" element={<AdminSubjects />} />
                <Route path="batches" element={<AdminBatches />} />
                <Route path="enrollments" element={<AdminEnrollments />} />
                <Route path="examinations" element={<AdminExaminations />} />
                <Route path="results" element={<AdminResults />} />
                <Route path="analytics" element={<AdminAnalytics />} />
                <Route path="ai-models" element={<AdminAIModels />} />
                <Route path="reports" element={<AdminReports />} />
                <Route path="audit-logs" element={<AdminAuditLogs />} />
                <Route path="system-health" element={<AdminSystemHealth />} />
                <Route path="settings" element={<AdminSettings />} />
              </Route>

              <Route path="*" element={<NotFoundPage />} />
            </Routes>
          </BrowserRouter>
        </ToastProvider>
      </AuthProvider>
    </ErrorBoundary>
    </QueryClientProvider>
  );
}
