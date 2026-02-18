import { useState } from "react";
import { api } from "./api/client";

function App() {
  const [description, setDescription] = useState("");
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const submit = async () => {
    if (!description.trim()) return;
    setLoading(true);
    try {
      const res = await api.post("/query", { description });
      setResult(res.data);
    } catch (err) {
      console.error(err);
      alert(
        "Došlo je do greške pri pozivu backend API-ja (http://localhost:8000/api/query).",
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ padding: 24, fontFamily: "sans-serif" }}>
      <h1>AI Patent Similarity – Automotive Connectivity</h1>

      <textarea
        value={description}
        onChange={(e) => setDescription(e.target.value)}
        rows={6}
        cols={80}
        placeholder="Describe your connector or in-vehicle data connectivity solution..."
      />
      <br />
      <button onClick={submit} disabled={loading}>
        {loading ? "Searching..." : "Search similar patents (demo)"}
      </button>

      <p style={{ color: "red", marginTop: 16, maxWidth: 650 }}>
        This tool is an academic prototype only. It does not provide legal
        advice or a freedom-to-operate opinion.
      </p>

      {result && (
        <div style={{ marginTop: 16 }}>
          <h2>Result (demo JSON)</h2>
          <pre style={{ background: "#f5f5f5", padding: 12 }}>
            {JSON.stringify(result, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}

export default App;
