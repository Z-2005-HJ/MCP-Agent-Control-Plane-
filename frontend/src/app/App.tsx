import { useEffect, useState } from "react";
import { Navigate, Route, Routes, useNavigate } from "react-router-dom";
import { api } from "../api/client";
import { Sidebar } from "../components/Sidebar";
import { LoginPage } from "../pages/LoginPage";
import { DashboardPage } from "../pages/DashboardPage";
import { AppsPage } from "../pages/AppsPage";
import { ToolsPage } from "../pages/ToolsPage";
import { ModelsPage } from "../pages/ModelsPage";
import { RunsPage } from "../pages/RunsPage";
import { RunDetailPage } from "../pages/RunDetailPage";
import { ApprovalsPage } from "../pages/ApprovalsPage";
import { QualityPage } from "../pages/QualityPage";
import { TenantsPage } from "../pages/TenantsPage";
import { AuditPage } from "../pages/AuditPage";
import type { AuthUser, NavItem } from "../types";

const navItems: NavItem[] = [
  { path: "/", label: "Dashboard" },
  { path: "/apps", label: "Runtime Apps" },
  { path: "/tools", label: "MCP Tools" },
  { path: "/models", label: "Models" },
  { path: "/runs", label: "Runs" },
  { path: "/approvals", label: "Approvals" },
  { path: "/quality", label: "Bad Cases & Eval" },
  { path: "/tenants", label: "Tenants & Keys" },
  { path: "/audit", label: "Audit" }
];

export function App() {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem("token"));
  const [user, setUser] = useState<AuthUser | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token) {
      setUser(null);
      return;
    }
    api
      .me(token)
      .then((result) => setUser(result as AuthUser))
      .catch((err: Error) => {
        setError(err.message);
        localStorage.removeItem("token");
        setToken(null);
      });
  }, [token]);

  if (!token || !user) {
    return (
      <LoginPage
        error={error}
        onLogin={async (email, password) => {
          const result = await api.login(email, password);
          localStorage.setItem("token", result.access_token);
          setToken(result.access_token);
          setError(null);
        }}
      />
    );
  }

  return (
    <div className="shell">
      <Sidebar items={navItems} />
      <main className="content">
        <div className="topbar">
          <div>
            <p className="eyebrow">Tenant</p>
            <strong>{user.tenant_id}</strong>
          </div>
          <button
            className="ghost"
            onClick={() => {
              localStorage.removeItem("token");
              setToken(null);
            }}
          >
            Sign out
          </button>
        </div>
        <Routes>
          <Route path="/" element={<DashboardPage token={token} />} />
          <Route path="/apps" element={<AppsPage token={token} />} />
          <Route path="/tools" element={<ToolsPage token={token} />} />
          <Route path="/models" element={<ModelsPage token={token} />} />
          <Route path="/runs" element={<RunsPage token={token} />} />
          <Route path="/runs/:runId" element={<RunDetailPage token={token} />} />
          <Route path="/approvals" element={<ApprovalsPage token={token} />} />
          <Route path="/quality" element={<QualityPage token={token} />} />
          <Route path="/tenants" element={<TenantsPage token={token} />} />
          <Route path="/audit" element={<AuditPage token={token} />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  );
}

