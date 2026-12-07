"use client";
import { useAuth } from "@/lib/auth";

export default function SettingsPage() {
  const { me } = useAuth();
  return (
    <div>
      <h1>Settings</h1>
      <div className="card">
        <div className="label">Email</div>
        <div>{me?.email}</div>
        <div className="label" style={{ marginTop: 12 }}>Role</div>
        <div>{me?.role}</div>
        <div className="label" style={{ marginTop: 12 }}>Organization</div>
        <div>{me?.organization_id}</div>
      </div>
    </div>
  );
}
