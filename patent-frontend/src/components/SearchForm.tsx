import { useState } from "react";

interface Props {
  onSearch: (description: string) => void;
  loading: boolean;
  error: string | null;
}

const EXAMPLES = [
  "Bežični konektor za prijenos podataka između IoT senzora i cloud platforme s ugrađenom enkripcijom",
  "Optički konektor za industrijska sučelja s podrškom za visoke brzine prijenosa i otpornost na smetnje",
  "Modularni data konektor za automobilske mreže koji podržava CAN, LIN i Ethernet protokole",
];

export default function SearchForm({ onSearch, loading, error }: Props) {
  const [description, setDescription] = useState("");

  const handleSubmit = () => {
    if (description.trim().length >= 10) {
      onSearch(description.trim());
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
      handleSubmit();
    }
  };

  return (
    <div className="max-w-2xl mx-auto">
      {/* Hero */}
      <div className="text-center mb-10">
        <div className="text-5xl mb-4">⚡</div>
        <h2 className="text-3xl font-bold text-gray-900 mb-3">
          Pretraži USPTO bazu patenata
        </h2>
        <p className="text-gray-500 text-lg">
          Opiši svoju ideju konektora za data connectivity.
          <br />
          AI će pretražiti bazu i analizirati je li slično već patentirano.
        </p>
      </div>

      {/* Form */}
      <div className="bg-white rounded-2xl shadow-sm border border-gray-200 p-6">
        <label className="block text-sm font-medium text-gray-700 mb-2">
          Opiši svoju ideju
        </label>
        <textarea
          className="w-full border border-gray-300 rounded-xl p-4 text-gray-900 placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent resize-none"
          rows={5}
          placeholder="Npr: Konektor koji omogućuje bežični prijenos podataka visokom brzinom između industrijskih robota, s podrškom za OPC-UA protokol i ugrađenim šifriranjem..."
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={loading}
        />
        <div className="flex items-center justify-between mt-2 mb-4">
          <span className="text-xs text-gray-400">
            {description.length} znakova (min. 10)
          </span>
          <span className="text-xs text-gray-400">Ctrl+Enter za pretragu</span>
        </div>

        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-3 mb-4 text-sm text-red-700">
            ❌ {error}
          </div>
        )}

        <button
          onClick={handleSubmit}
          disabled={loading || description.trim().length < 10}
          className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed text-white font-semibold py-3 px-6 rounded-xl transition-colors flex items-center justify-center gap-2"
        >
          {loading ? (
            <>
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
              Pretražujem USPTO i analiziram s AI...
            </>
          ) : (
            <>🔍 Pretraži patente</>
          )}
        </button>
      </div>

      {/* Loading steps */}
      {loading && (
        <div className="mt-4 bg-blue-50 border border-blue-100 rounded-xl p-4">
          <p className="text-sm font-medium text-blue-800 mb-2">
            Tijek pretrage:
          </p>
          <div className="space-y-1 text-sm text-blue-700">
            <div>
              ⏳ Korak 1/3 — Claude AI analizira tvoj opis i ekstrahira ključne
              pojmove...
            </div>
            <div>
              ⏳ Korak 2/3 — Pretraga USPTO PatentsView baze patenata...
            </div>
            <div>
              ⏳ Korak 3/3 — Claude AI analizira sličnost pronađenih patenata...
            </div>
          </div>
        </div>
      )}

      {/* Examples */}
      {!loading && (
        <div className="mt-6">
          <p className="text-xs font-medium text-gray-500 mb-2 uppercase tracking-wide">
            Primjeri opisa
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
