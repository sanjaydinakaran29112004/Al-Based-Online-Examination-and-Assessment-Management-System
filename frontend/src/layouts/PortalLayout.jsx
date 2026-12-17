import React, { useState, useEffect } from "react";
import { Link, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  LayoutDashboard, FileText, BookOpen, Brain, ClipboardList, CheckSquare,
  Award, BarChart3, Sparkles, MessageSquare, Bell, User, Users, Building2,
  Calendar, Layers, ShieldCheck, Activity, Cpu, Settings, Download, Menu, X,
  LogOut, GraduationCap, ChevronLeft, ChevronRight,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { BRANDING } from "../config/branding";
import api from "../services/api";

const NAV_BY_ROLE = {
  student: [
    { label: "Dashboard", path: "/student/dashboard", icon: LayoutDashboard },
    { label: "Examinations", path: "/student/examinations", icon: ClipboardList },
    { label: "Results", path: "/student/results", icon: Award },
    { label: "Performance", path: "/student/performance", icon: BarChart3 },
    { label: "Adaptive Practice", path: "/student/practice", icon: Brain },
    { label: "Recommendations", path: "/student/recommendations", icon: Sparkles },
    { label: "Reports", path: "/student/reports", icon: Download },
    { label: "Feedback & Revaluation", path: "/student/feedback", icon: MessageSquare },
    { label: "Notifications", path: "/student/notifications", icon: Bell },
    { label: "Profile", path: "/student/profile", icon: User },
  ],
  faculty: [
    { label: "Dashboard", path: "/faculty/dashboard", icon: LayoutDashboard },
    { label: "Subjects", path: "/faculty/subjects", icon: BookOpen },
    { label: "Students", path: "/faculty/students", icon: Users },
    { label: "Question Bank", path: "/faculty/question-bank", icon: FileText },
    { label: "AI Question Generator", path: "/faculty/ai-question-generator", icon: Sparkles },
    { label: "Examinations", path: "/faculty/examinations", icon: ClipboardList },
    { label: "Schedule", path: "/faculty/schedule", icon: Calendar },
    { label: "Evaluations", path: "/faculty/evaluations", icon: CheckSquare },
    { label: "Results", path: "/faculty/results", icon: Award },
    { label: "Analytics", path: "/faculty/analytics", icon: BarChart3 },
    { label: "Integrity Review", path: "/faculty/integrity-review", icon: ShieldCheck },
    { label: "Feedback", path: "/faculty/feedback", icon: MessageSquare },
    { label: "Reports", path: "/faculty/reports", icon: Download },
    { label: "Profile", path: "/faculty/profile", icon: User },
  ],
  admin: [
    { label: "Dashboard", path: "/admin/dashboard", icon: LayoutDashboard },
    { label: "Students", path: "/admin/students", icon: Users },
    { label: "Faculty", path: "/admin/faculty", icon: User },
    { label: "Departments", path: "/admin/departments", icon: Building2 },
    { label: "Academic Years", path: "/admin/academic-years", icon: Calendar },
    { label: "Semesters", path: "/admin/semesters", icon: Layers },
    { label: "Courses", path: "/admin/courses", icon: BookOpen },
    { label: "Subjects", path: "/admin/subjects", icon: FileText },
    { label: "Batches", path: "/admin/batches", icon: Users },
    { label: "Enrollments", path: "/admin/enrollments", icon: CheckSquare },
    { label: "Examinations", path: "/admin/examinations", icon: ClipboardList },
    { label: "Results", path: "/admin/results", icon: Award },
    { label: "Analytics", path: "/admin/analytics", icon: BarChart3 },
    { label: "AI Models", path: "/admin/ai-models", icon: Cpu },
    { label: "Reports", path: "/admin/reports", icon: Download },
    { label: "Audit Logs", path: "/admin/audit-logs", icon: ShieldCheck },
    { label: "System Health", path: "/admin/system-health", icon: Activity },
    { label: "Settings", path: "/admin/settings", icon: Settings },
  ],
};

export default function PortalLayout() {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifs, setNotifs] = useState([]);

  const navItems = NAV_BY_ROLE[user?.role] || [];

  useEffect(() => {
    let active = true;
    const loadUnread = async () => {
      try {
        const res = await api.get("/notifications/unread-count");
        if (active) setUnreadCount(res.data.data?.unreadCount || 0);
      } catch {
        // ignore
      }
    };
    loadUnread();
    const timer = setInterval(loadUnread, 30000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, []);

  const toggleNotifDropdown = async () => {
    const next = !notifOpen;
    setNotifOpen(next);
    if (next) {
      try {
        const res = await api.get("/notifications");
        setNotifs(res.data.data?.slice(0, 6) || []);
      } catch {
        setNotifs([]);
      }
    }
  };

  const handleMarkAllRead = async () => {
    try {
      await api.patch("/notifications/read-all");
      setUnreadCount(0);
      setNotifs((prev) => prev.map((n) => ({ ...n, isRead: true })));
    } catch {
      // ignore
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const SidebarContent = () => (
    <div className="flex flex-col h-full bg-[#0F172A] text-slate-200">
      <div className="h-16 px-4 flex items-center justify-between border-b border-slate-800">
        <Link to={`/${user?.role}/dashboard`} className="flex items-center gap-2.5 overflow-hidden">
          <div className="w-8 h-8 rounded-lg bg-[#2563EB] flex items-center justify-center text-white shrink-0">
            <GraduationCap className="w-5 h-5" />
          </div>
          {!collapsed && <span className="font-bold text-white text-base truncate">{BRANDING.appName}</span>}
        </Link>
        <button
          onClick={() => setCollapsed(!collapsed)}
          className="hidden lg:flex p-1 rounded hover:bg-slate-800 text-slate-400"
          title="Toggle sidebar"
        >
          {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto py-3 px-2 space-y-1">
        {navItems.map((item) => {
          const Icon = item.icon;
          const active = location.pathname === item.path || location.pathname.startsWith(item.path + "/");
          return (
            <Link
              key={item.path}
              to={item.path}
              onClick={() => setMobileOpen(false)}
              className={`flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                active
                  ? "bg-[#2563EB] text-white"
                  : "text-slate-300 hover:bg-slate-800 hover:text-white"
              }`}
            >
              <Icon className="w-4 h-4 shrink-0" />
              {!collapsed && <span className="truncate">{item.label}</span>}
            </Link>
          );
        })}
      </nav>

      <div className="p-3 border-t border-slate-800">
        <button
          onClick={handleLogout}
          className="w-full flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium text-slate-300 hover:bg-slate-800 hover:text-white"
        >
          <LogOut className="w-4 h-4 shrink-0" />
          {!collapsed && <span>Sign Out</span>}
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#F8FAFC]">
      {/* Desktop Sidebar */}
      <aside className={`hidden lg:block shrink-0 transition-all duration-200 ${collapsed ? "w-16" : "w-64"}`}>
        <div className="sticky top-0 h-screen">
          <SidebarContent />
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-black/40" onClick={() => setMobileOpen(false)} />
          <div className="relative w-64 max-w-xs h-full z-10">
            <SidebarContent />
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-20 h-16 bg-white border-b border-[#E2E8F0] px-4 sm:px-6 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button onClick={() => setMobileOpen(true)} className="lg:hidden p-2 rounded-lg hover:bg-slate-100">
              {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
            <span className="text-xs font-semibold uppercase tracking-wider px-2.5 py-1 rounded-full bg-blue-50 text-[#2563EB]">
              {user?.role} Portal
            </span>
          </div>

          <div className="flex items-center gap-4">
            <div className="relative">
              <button
                onClick={toggleNotifDropdown}
                className="relative p-2 rounded-lg hover:bg-slate-100 text-[#64748B]"
                aria-label="Notifications"
              >
                <Bell className="w-5 h-5" />
                {unreadCount > 0 && (
                  <span className="absolute top-1 right-1 w-4 h-4 rounded-full bg-[#DC2626] text-white text-[10px] font-bold flex items-center justify-center">
                    {unreadCount > 9 ? "9+" : unreadCount}
                  </span>
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 bg-white border border-[#E2E8F0] rounded-xl shadow-lg z-40 overflow-hidden">
                  <div className="px-4 py-2.5 border-b border-[#E2E8F0] flex items-center justify-between">
                    <span className="text-sm font-semibold text-[#0F172A]">Notifications</span>
                    <button onClick={handleMarkAllRead} className="text-xs text-[#2563EB] hover:underline">
                      Mark all read
                    </button>
                  </div>
                  <div className="max-h-72 overflow-y-auto divide-y divide-[#E2E8F0]">
                    {notifs.length === 0 ? (
                      <p className="p-4 text-xs text-[#64748B] text-center">No notifications yet.</p>
                    ) : (
                      notifs.map((n) => (
                        <div key={n.id} className={`p-3 text-xs ${n.isRead ? "bg-white" : "bg-blue-50/50"}`}>
                          <p className="font-semibold text-[#0F172A]">{n.title}</p>
                          <p className="text-[#64748B] mt-0.5">{n.message}</p>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            <div className="flex items-center gap-2.5 pl-3 border-l border-[#E2E8F0]">
              <div className="w-8 h-8 rounded-full bg-[#0F172A] text-white flex items-center justify-center text-xs font-bold">
                {(user?.fullName || "U").charAt(0).toUpperCase()}
              </div>
              <div className="hidden sm:block text-left">
                <p className="text-xs font-semibold text-[#0F172A] leading-none">{user?.fullName}</p>
                <p className="text-[11px] text-[#64748B] mt-0.5">{user?.email}</p>
              </div>
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
