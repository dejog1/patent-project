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
        <div style={{ marginTop: 24 }}>
          <h2>Results</h2>
          <p>
            Query ID: <code>{result.query_id}</code>
          </p>
          <p>
            Candidates: {result.summary.num_candidates} | Above threshold (
            {result.summary.similarity_threshold_used}):{" "}
            {result.summary.num_above_threshold}
          </p>
          <p style={{ fontStyle: "italic", maxWidth: 700 }}>
            {result.summary.note}
          </p>

          <div
            style={{
              marginTop: 16,
              display: "flex",
              flexDirection: "column",
              gap: 12,
            }}
          >
            {result.results.map((patent: any) => (
              <div
                key={patent.patent_id}
                style={{
                  border: "1px solid #ddd",
                  borderRadius: 8,
                  padding: 12,
                  maxWidth: 800,
                }}
              >
                <h3 style={{ marginTop: 0 }}>
                  {patent.title}{" "}
                  <span style={{ fontSize: 12, color: "#666" }}>
                    ({patent.publication_number})
                  </span>
                </h3>
                <p style={{ margin: 0 }}>
                  <strong>Assignee:</strong> {patent.assignee || "Unknown"} |{" "}
                  <strong>Jurisdiction:</strong>{" "}
                  {patent.jurisdiction || "Unknown"}
                </p>
                <p style={{ margin: "4px 0" }}>
                  <strong>Status:</strong> {patent.legal_status || "UNKNOWN"}
                </p>
                <p style={{ margin: "4px 0" }}>
                  <strong>Similarity:</strong> {patent.similarity_label} (
                  {patent.similarity_score.toFixed(2)})
                </p>
                <p style={{ margin: "4px 0" }}>{patent.explanation}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
