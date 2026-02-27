import { useState } from "react";

interface Props {
  onSearch: (description: string, source: string) => void;
  loading: boolean;
  error: string | null;
}

const EXAMPLES = [
  "Wireless connector for high-speed data transfer between IoT sensors and cloud platform with built-in AES encryption",
  "Optical connector for industrial interfaces supporting 10Gbps data transmission with electromagnetic interference resistance",
  "Modular data connector for automotive networks supporting CAN, LIN and Ethernet protocols with hot-swap capability",
];

export default function SearchForm({ onSearch, loading, error }: Props) {
  const [description, setDescription] = useState("");

  const handleSubmit = (source: string) => {
    if (description.trim().length >= 10) {
      onSearch(description.trim(), source);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
      handleSubmit("uspto");
    }
  };

  const canSearch = !loading && description.trim().length >= 10;

  return (
    <div className="max-w-2xl mx-auto">
      <div className="text-center mb-10">
        <div className="text-5xl mb-4">⚡</div>
        <h2 className="text-3xl font-bold text-gray-900 mb-3">
          Patent Search Tool
        </h2>
        <p className="text-gray-500 text-lg">
          Describe your idea and choose which patent database to search.
        </p>
      </div>

      <div className="bg-white rounded-2xl shadow-sm border border-gray-200 p-6">
        <label className="block text-sm font-medium text-gray-700 mb-2">
          Describe your idea
        </label>
        <textarea
          className="w-full border border-gray-300 rounded-xl p-4 text-gray-900 placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent resize-none"
          rows={5}
          placeholder="E.g: A connector that enables high-speed wireless data transfer between industrial robots, with OPC-UA protocol support and built-in encryption..."
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={loading}
        />
        <div className="flex items-center justify-between mt-2 mb-5">
          <span className="text-xs text-gray-400">
            {description.length} characters (min. 10)
          </span>
          <span className="text-xs text-gray-400">
            Ctrl+Enter to search USPTO
          </span>
        </div>

        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-3 mb-4 text-sm text-red-700">
            ❌ {error}
          </div>
        )}

        {/* 3 search buttons */}
        <div className="grid grid-cols-1 gap-3">
          {/* USPTO */}
          <button
            onClick={() => handleSubmit("uspto")}
            disabled={!canSearch}
            className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed text-white font-semibold py-3 px-6 rounded-xl transition-colors flex items-center justify-center gap-2"
          >
            {loading ? (
              <svg
                className="animate-spin h-5 w-5"
                fill="none"
                viewBox="0 0 24 24"
              >
                <circle
                  className="opacity-25"
                  cx="12"
                  cy="12"
                  r="10"
                  stroke="currentColor"
                  strokeWidth="4"
                />
                <path
                  className="opacity-75"
                  fill="currentColor"
                  d="M4 12a8 8 0 018-8v8H4z"
                />
              </svg>
            ) : (
              "🇺🇸"
            )}
            Search USPTO — US Patents
          </button>

          {/* EPO */}
          <button
            onClick={() => handleSubmit("epo")}
            disabled={!canSearch}
            className="w-full bg-orange-500 hover:bg-orange-600 disabled:bg-gray-300 disabled:cursor-not-allowed text-white font-semibold py-3 px-6 rounded-xl transition-colors flex items-center justify-center gap-2"
          >
            {loading ? (
              <svg
                className="animate-spin h-5 w-5"
                fill="none"
                viewBox="0 0 24 24"
              >
                <circle
                  className="opacity-25"
                  cx="12"
                  cy="12"
                  r="10"
                  stroke="currentColor"
                  strokeWidth="4"
                />
                <path
                  className="opacity-75"
                  fill="currentColor"
                  d="M4 12a8 8 0 018-8v8H4z"
                />
              </svg>
            ) : (
              "🇪🇺"
            )}
            Search EPO — European & International Patents
          </button>
        </div>
      </div>

      {loading && (
        <div className="mt-4 bg-blue-50 border border-blue-100 rounded-xl p-4">
          <p className="text-sm font-medium text-blue-800 mb-2">
            Search in progress...
          </p>
          <div className="space-y-1 text-sm text-blue-700">
            <div>
              ⏳ Step 1/3 — AI extracts keywords from your description...
            </div>
            <div>⏳ Step 2/3 — Searching patent database(s)...</div>
            <div>⏳ Step 3/3 — AI analyzes similarity of top patents...</div>
          </div>
        </div>
      )}

      {!loading && (
        <div className="mt-6">
          <p className="text-xs font-medium text-gray-500 mb-2 uppercase tracking-wide">
            Example descriptions
          </p>
          <div className="space-y-2">
            {EXAMPLES.map((ex, i) => (
              <button
                key={i}
                onClick={() => setDescription(ex)}
                className="w-full text-left text-sm text-gray-600 bg-white border border-gray-200 rounded-lg px-4 py-2.5 hover:border-blue-300 hover:text-blue-700 transition-colors"
              >
                💡 {ex}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
