import { useState } from "react";
import SearchForm from "./components/SearchForm";
import SearchResults from "./components/SearchResults";
import type { SearchResponse } from "./types/patent";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export default function App() {
  const [results, setResults] = useState<SearchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSearch = async (description: string, source: string = "both") => {
    setLoading(true);
    setError(null);
    setResults(null);

    try {
      const resp = await fetch(`${API_URL}/api/search/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ description, source }),
      });

      if (!resp.ok) {
        const err = await resp.json();
        throw new Error(err.detail || "Server error");
      }

      const data: SearchResponse = await resp.json();
      setResults(data);
    } catch (e: any) {
      setError(
        e.message || "Unexpected error. Check if the backend is running.",
      );
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setResults(null);
    setError(null);
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white border-b border-gray-200 shadow-sm">
        <div className="max-w-5xl mx-auto px-6 py-4 flex items-center gap-3">
          <span className="text-2xl">🔍</span>
          <div>
            <h1 className="text-xl font-bold text-gray-900">Patent Search</h1>
            <p className="text-xs text-gray-500">
              Data Connectivity · USPTO + EPO Database
            </p>
          </div>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-6 py-8">
        {!results ? (
          <SearchForm onSearch={handleSearch} loading={loading} error={error} />
        ) : (
          <SearchResults results={results} onNewSearch={handleReset} />
        )}
      </main>

      <footer className="text-center text-xs text-gray-400 py-6">
        ⚠️ Results are informational and do not constitute legal advice. Consult
        a patent attorney.
      </footer>
    </div>
  );
}
