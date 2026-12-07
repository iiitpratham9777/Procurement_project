"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/lib/auth";

const NAV: Array<{ href: string; label: string; roles?: string[] }> = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/purchase-requests", label: "Purchase Requests" },
  { href: "/suppliers", label: "Suppliers" },
  { href: "/approvals", label: "Approvals", roles: ["APPROVER"] },
  { href: "/purchase-orders", label: "Purchase Orders", roles: ["APPROVER", "ORGANIZATION_ADMIN"] },
  { href: "/ai-observability", label: "AI Observability", roles: ["PROCUREMENT_MANAGER", "ORGANIZATION_ADMIN", "APPROVER"] },
];

export function Shell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { me, loading, logout } = useAuth();

  if (loading) return <div style={{ padding: 40, textAlign: "center" }}>Loading…</div>;
  if (pathname === "/login" || !me) return <>{children}</>;

  const visible = NAV.filter((n) => !n.roles || n.roles.includes(me.role));

  return (
    <div style={{ display: "grid", gridTemplateColumns: "220px 1fr", minHeight: "100vh" }}>
      <aside style={{ background: "var(--surface)", borderRight: "1px solid var(--border)", padding: 20 }}>
        <div style={{ fontWeight: 700, fontSize: 16, marginBottom: 4 }}>Procurement AI</div>
        <div className="muted" style={{ fontSize: 12, marginBottom: 24 }}>{me.full_name} · {me.role}</div>
        <nav style={{ display: "flex", flexDirection: "column", gap: 4 }}>
          {visible.map((n) => (
            <Link
              key={n.href}
              href={n.href}
              style={{
                padding: "8px 12px",
                borderRadius: 6,
                background: pathname.startsWith(n.href) ? "var(--surface-2)" : "transparent",
                color: pathname.startsWith(n.href) ? "var(--accent)" : "var(--text)",
              }}
            >
              {n.label}
            </Link>
          ))}
        </nav>
        <button className="btn" onClick={logout} style={{ marginTop: 24, width: "100%" }}>Sign out</button>
      </aside>
      <main style={{ padding: 32, overflow: "auto" }}>{children}</main>
    </div>
  );
}
