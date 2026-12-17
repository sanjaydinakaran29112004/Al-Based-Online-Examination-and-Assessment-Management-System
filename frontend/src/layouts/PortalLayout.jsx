import React, { useState, useEffect } from "react";
import { Link, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  LayoutDashboard, FileText, BookOpen, Brain, ClipboardList, CheckSquare,
  Award, BarChart3, Sparkles, MessageSquare, Bell, User, Users, Building2,
  Calendar, ShieldCheck, Settings, Download, Menu, X,
  LogOut, BookOpenCheck, ChevronLeft, ChevronRight, ChevronDown,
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
    { label: "Department Management", path: "/admin/departments", icon: Building2 },
    { label: "Academic Years", path: "/admin/academic-years", icon: Calendar },
    { label: "Subjects", path: "/admin/subjects", icon: FileText },
    { label: "Batches", path: "/admin/batches", icon: Users },
    { label: "Enrollments", path: "/admin/enrollments", icon: CheckSquare },
    { label: "Examinations", path: "/admin/examinations", icon: ClipboardList },
    { label: "Results", path: "/admin/results", icon: Award },
    { label: "Analytics", path: "/admin/analytics", icon: BarChart3 },
    { label: "Reports", path: "/admin/reports", icon: Download },
    { label: "Audit Logs", path: "/admin/audit-logs", icon: ShieldCheck },
    { label: "Settings", path: "/admin/settings", icon: Settings },
  ],
};

function formatSegment(seg) {
  return seg.split("-").map((w) => w.charAt(0).toUpperCase() + w.slice(1)).join(" ");
}

export default function PortalLayout() {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const [notifOpen, setNotifOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [notifs, setNotifs] = useState([]);

  const navItems = NAV_BY_ROLE[user?.role] || [];
  const pathSegments = location.pathname.split("/").filter(Boolean);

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
    setProfileOpen(false);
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
    <div className="flex flex-col h-full bg-[#142D35] text-white border-r border-white/10">
      <div className="h-16 px-4 flex items-center justify-between border-b border-white/10 shrink-0">
        <Link to={`/${user?.role}/dashboard`} className="flex items-center gap-2.5 overflow-hidden">
          <div className="w-8 h-8 rounded-lg bg-[#0F766E] flex items-center justify-center text-white shrink-0">
            <BookOpenCheck className="w-[18px] h-[18px]" />
          </div>
          {!collapsed && (
            <span className="font-heading font-bold text-white text-base tracking-tight truncate">
              {BRANDING.appName}
            </span>
          )}
        </Link>
        <button
          onClick={() => setCollapsed(!collapsed)}
          className="hidden lg:flex p-1.5 rounded-lg hover:bg-white/10 text-slate-300 hover:text-white transition-colors"
          title="Toggle sidebar"
          aria-label="Toggle sidebar"
        >
          {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto py-3 px-2.5 space-y-1">
        {navItems.map((item) => {
          const Icon = item.icon;
          const active = location.pathname === item.path || location.pathname.startsWith(item.path + "/");
          return (
            <Link
              key={item.path}
              to={item.path}
              onClick={() => setMobileOpen(false)}
              title={collapsed ? item.label : undefined}
              className={`h-[42px] flex items-center gap-3 px-3 rounded-lg text-[13px] font-medium transition-colors ${
                active
                  ? "bg-[#0F766E] text-white shadow-sm"
                  : "text-slate-300 hover:bg-white/10 hover:text-white"
              }`}
            >
              <Icon className="w-[18px] h-[18px] shrink-0" />
              {!collapsed && <span className="truncate">{item.label}</span>}
            </Link>
          );
        })}
      </nav>

      <div className="p-3 border-t border-white/10">
        <button
          onClick={handleLogout}
          className="w-full h-[42px] flex items-center gap-3 px-3 rounded-lg text-[13px] font-medium text-slate-300 hover:bg-white/10 hover:text-red-300 transition-colors"
        >
          <LogOut className="w-[18px] h-[18px] shrink-0" />
          {!collapsed && <span>Sign Out</span>}
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#F4F7F9]">
      <aside className={`hidden lg:block shrink-0 transition-all duration-200 ${collapsed ? "w-[72px]" : "w-[248px]"}`}>
        <div className="sticky top-0 h-screen">
          <SidebarContent />
        </div>
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-[#142D35]/50" onClick={() => setMobileOpen(false)} />
          <div className="relative w-[248px] max-w-xs h-full z-10">
            <SidebarContent />
          </div>
        </div>
      )}

      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-20 h-16 bg-white border-b border-[#DCE4E8] px-4 sm:px-6 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-lg hover:bg-[#F4F7F9] text-[#172B36]"
              aria-label="Open menu"
            >
              {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>

            <nav aria-label="Breadcrumb" className="hidden sm:flex items-center gap-2 text-xs text-[#64748B] truncate">
              <span className="font-bold uppercase tracking-wider text-[#0F766E]">{user?.role}</span>
              {pathSegments.slice(1).map((seg, i) => (
                <React.Fragment key={seg + i}>
                  <span className="text-[#DCE4E8]">/</span>
                  <span className={i === pathSegments.length - 2 ? "font-semibold text-[#172B36] truncate" : "truncate"}>
                    {seg.length === 24 ? "Detail" : formatSegment(seg)}
                  </span>
                </React.Fragment>
              ))}
            </nav>
          </div>

          <div className="flex items-center gap-3">
            <div className="relative">
              <button
                onClick={toggleNotifDropdown}
                className="relative p-2 rounded-lg hover:bg-[#F4F7F9] text-[#64748B] hover:text-[#172B36] transition-colors"
                aria-label="Notifications"
              >
                <Bell className="w-5 h-5" />
                {unreadCount > 0 && (
                  <span className="absolute top-1 right-1 w-4 h-4 rounded-full bg-[#0891B2] text-white text-[10px] font-bold flex items-center justify-center">
                    {unreadCount > 9 ? "9+" : unreadCount}
                  </span>
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 bg-white border border-[#DCE4E8] rounded-xl shadow-md z-40 overflow-hidden">
                  <div className="px-4 py-3 border-b border-[#DCE4E8] flex items-center justify-between bg-[#F4F7F9]">
                    <span className="text-xs font-bold uppercase tracking-wider text-[#172B36]">Notifications</span>
                    <button onClick={handleMarkAllRead} className="text-xs font-semibold text-[#0F766E] hover:underline">
                      Mark all read
                    </button>
                  </div>
                  <div className="max-h-72 overflow-y-auto divide-y divide-[#DCE4E8]">
                    {notifs.length === 0 ? (
                      <p className="p-5 text-xs text-[#64748B] text-center">No notifications yet.</p>
                    ) : (
                      notifs.map((n) => (
                        <div key={n.id} className={`p-3.5 text-xs ${n.isRead ? "bg-white" : "bg-[#0891B2]/5"}`}>
                          <p className="font-semibold text-[#172B36]">{n.title}</p>
                          <p className="text-[#64748B] mt-0.5">{n.message}</p>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            <div className="relative pl-3 border-l border-[#DCE4E8]">
              <button
                onClick={() => { setProfileOpen(!profileOpen); setNotifOpen(false); }}
                className="flex items-center gap-2.5 p-1 rounded-lg hover:bg-[#F4F7F9] transition-colors"
              >
                <div className="w-8 h-8 rounded-lg bg-[#0F766E] text-white flex items-center justify-center text-xs font-bold">
                  {(user?.fullName || "U").charAt(0).toUpperCase()}
                </div>
                <div className="hidden sm:block text-left">
                  <p className="text-xs font-semibold text-[#172B36] leading-none">{user?.fullName}</p>
                  <p className="text-[11px] text-[#64748B] mt-0.5 capitalize">{user?.role}</p>
                </div>
                <ChevronDown className="w-3.5 h-3.5 text-[#64748B] hidden sm:block" />
              </button>

              {profileOpen && (
                <div className="absolute right-0 mt-2 w-56 bg-white border border-[#DCE4E8] rounded-xl shadow-md z-40 py-1.5 overflow-hidden">
                  <div className="px-4 py-2.5 border-b border-[#DCE4E8] bg-[#F4F7F9]/60">
                    <p className="text-xs font-bold text-[#172B36] truncate">{user?.fullName}</p>
                    <p className="text-[11px] text-[#64748B] truncate">{user?.email}</p>
                  </div>
                  {user?.role !== "admin" && (
                    <Link
                      to={`/${user?.role}/profile`}
                      onClick={() => setProfileOpen(false)}
                      className="flex items-center gap-2 px-4 py-2 text-xs font-medium text-[#172B36] hover:bg-[#F4F7F9]"
                    >
                      <User className="w-3.5 h-3.5 text-[#64748B]" /> Profile & Password
                    </Link>
                  )}
                  <button
                    onClick={handleLogout}
                    className="w-full flex items-center gap-2 px-4 py-2 text-xs font-medium text-[#DC2626] hover:bg-[#DC2626]/5"
                  >
                    <LogOut className="w-3.5 h-3.5" /> Sign Out
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          <div className="space-y-6">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
}
