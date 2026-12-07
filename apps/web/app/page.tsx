async function getApiHealth() {
  try {
    const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/health`, { cache: "no-store" });
    return res.ok ? "ok" : `http ${res.status}`;
  } catch {
    return "unreachable";
  }
}

export default async function Home() {
  const api = await getApiHealth();
  return (
    <main style={{ maxWidth: 720, margin: "80px auto", padding: "0 24px" }}>
      <h1 style={{ fontSize: 32, marginBottom: 8 }}>Procurement AI</h1>
      <p style={{ opacity: 0.7 }}>Phase 1 — platform skeleton</p>
      <ul style={{ marginTop: 24, lineHeight: 1.8 }}>
        <li>API health: <strong>{api}</strong></li>
        <li>API docs: <a style={{ color: "#7cb3ff" }} href={`${process.env.NEXT_PUBLIC_API_URL}/docs`}>/docs</a></li>
        <li>Next phases: models → auth → workflow → AI agents → UI</li>
      </ul>
    </main>
  );
}
