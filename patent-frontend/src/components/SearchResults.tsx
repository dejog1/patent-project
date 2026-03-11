// src/components/SearchResults.tsx
import type { SearchResponse, SimilarPatent } from "../types/patent";

interface Props {
  results: SearchResponse;
  onNewSearch: () => void;
}

// Mapa baza → vizualni stil badge-a
const DATABASE_STYLES: Record<
  string,
  { bg: string; text: string; border: string; flag: string }
> = {
  USPTO: {
    bg: "bg-blue-100",
    text: "text-blue-800",
    border: "border-blue-200",
    flag: "🇺🇸",
  },
  EPO: {
    bg: "bg-orange-100",
    text: "text-orange-800",
    border: "border-orange-200",
    flag: "🇪🇺",
  },
  WIPO: {
    bg: "bg-purple-100",
    text: "text-purple-800",
    border: "border-purple-200",
    flag: "🌍",
  },
  DPMA: {
    bg: "bg-yellow-100",
    text: "text-yellow-800",
    border: "border-yellow-200",
    flag: "🇩🇪",
  },
  JPO: {
    bg: "bg-red-100",
    text: "text-red-800",
    border: "border-red-200",
    flag: "🇯🇵",
  },
  CNIPA: {
    bg: "bg-red-100",
    text: "text-red-800",
    border: "border-red-200",
    flag: "🇨🇳",
  },
  KIPO: {
    bg: "bg-teal-100",
    text: "text-teal-800",
    border: "border-teal-200",
    flag: "🇰🇷",
  },
  "IP Australia": {
    bg: "bg-green-100",
    text: "text-green-800",
    border: "border-green-200",
    flag: "🇦🇺",
  },
};

function getDbStyle(source?: string) {
  return (
    DATABASE_STYLES[source ?? ""] ?? {
      bg: "bg-gray-100",
      text: "text-gray-700",
      border: "border-gray-200",
      flag: "📄",
    }
  );
}

function DatabaseBadge({ source }: { source?: string }) {
  const style = getDbStyle(source);
  return (
    <span
      className={`inline-flex items-center gap-1 text-xs font-semibold px-2.5 py-0.5 rounded-full border ${style.bg} ${style.text} ${style.border}`}
    >
      {style.flag} {source ?? "Unknown"}
    </span>
  );
}

function PatentCard({ patent, rank }: { patent: SimilarPatent; rank: number }) {
  const dbStyle = getDbStyle(patent.source);

  return (
    <div
      className={`bg-white rounded-2xl border-2 p-6 shadow-sm ${dbStyle.border}`}
    >
      {/* Header */}
      <div className="flex items-start justify-between gap-4 mb-3">
        <div className="flex items-center gap-2 flex-wrap">
          <span className="text-xs font-bold text-gray-400">#{rank}</span>
          <span className="inline-flex items-center gap-1.5 text-xs font-semibold px-2.5 py-1 rounded-full border bg-red-100 text-red-800 border-red-200">
            🔴 {patent.similarity_percent}% sličnosti
          </span>
          {/* Baza iz koje je patent */}
          <DatabaseBadge source={patent.source} />
        </div>
        <span className="text-xs text-gray-400 shrink-0 font-mono">
          {patent.patent_number}
        </span>
      </div>

      {/* Title */}
      <h3 className="font-semibold text-gray-900 mb-1 leading-snug">
        {patent.title}
      </h3>

      {/* Meta */}
      <div className="flex flex-wrap gap-x-4 gap-y-0.5 text-xs text-gray-500 mb-3">
        {patent.assignee && <span>🏢 {patent.assignee}</span>}
        {patent.publication_date && <span>📅 {patent.publication_date}</span>}
      </div>

      {/* Abstract */}
      {patent.abstract && (
        <p className="text-sm text-gray-600 mb-4 line-clamp-3">
          {patent.abstract}
        </p>
      )}

      {/* AI analiza */}
      <div className="bg-blue-50 rounded-xl p-4 mb-3">
        <p className="text-xs font-medium text-blue-700 mb-1">
          🤖 AI Analiza Sličnosti
        </p>
        <p className="text-sm text-blue-900">{patent.explanation}</p>
      </div>

      {/* Features grid */}
      <div className="grid grid-cols-2 gap-3 mb-4">
        {patent.overlapping_features.length > 0 && (
          <div>
            <p className="text-xs font-medium text-green-700 mb-1">
              ✅ Preklapajuće značajke
            </p>
            <ul className="text-xs text-gray-600 space-y-0.5">
              {patent.overlapping_features.slice(0, 4).map((f, i) => (
                <li key={i}>• {f}</li>
              ))}
            </ul>
          </div>
        )}
        {patent.differences.length > 0 && (
          <div>
            <p className="text-xs font-medium text-gray-500 mb-1">❌ Razlike</p>
            <ul className="text-xs text-gray-600 space-y-0.5">
              {patent.differences.slice(0, 3).map((d, i) => (
                <li key={i}>• {d}</li>
              ))}
            </ul>
          </div>
        )}
      </div>

      {/* PDF Link — direktan link na PDF dokument */}
      <a
        href={patent.uspto_link}
        target="_blank"
        rel="noopener noreferrer"
        className={`inline-flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-lg border transition-colors ${dbStyle.bg} ${dbStyle.text} ${dbStyle.border} hover:opacity-80`}
      >
        📄 Otvori PDF — {patent.source ?? "Patent"}
      </a>
    </div>
  );
}

export default function SearchResults({ results, onNewSearch }: Props) {
  const total = results.similar_patents.length;

  // Grupiraj po bazi za statistiku
  const dbCounts = results.similar_patents.reduce<Record<string, number>>(
    (acc, p) => {
      const db = p.source ?? "Unknown";
      acc[db] = (acc[db] ?? 0) + 1;
      return acc;
    },
    {},
  );

  return (
    <div>
      <button
        onClick={onNewSearch}
        className="mb-6 flex items-center gap-2 text-sm text-gray-600 hover:text-blue-600 transition-colors"
      >
        ← Nova pretraga
      </button>

      {/* Status banner */}
      <div
        className={`rounded-2xl p-5 mb-6 border-2 ${
          total === 0
            ? "bg-green-50 border-green-300"
            : "bg-red-50 border-red-300"
        }`}
      >
        <p
          className={`font-semibold text-lg mb-1 ${total === 0 ? "text-green-800" : "text-red-800"}`}
        >
          {total === 0
            ? "✅ Nije pronađen visoko sličan patent"
            : `⚠️ Pronađeno ${total} visoko sličan/ih patent/a!`}
        </p>
        <p className="text-sm text-gray-700">{results.message}</p>

        {/* Breakdown po bazama */}
        {total > 0 && (
          <div className="flex gap-2 mt-3 flex-wrap">
            {Object.entries(dbCounts).map(([db, count]) => {
              const style = getDbStyle(db);
              return (
                <span
                  key={db}
                  className={`inline-flex items-center gap-1 text-xs font-semibold px-2.5 py-1 rounded-full border ${style.bg} ${style.text} ${style.border}`}
                >
                  {style.flag} {db}: {count}
                </span>
              );
            })}
          </div>
        )}
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-6">
        {[
          { label: "Patents Searched", value: results.total_found },
          { label: "Similar (≥75%)", value: total },
          { label: "Keywords Used", value: results.keywords.length },
          { label: "CPC Classes", value: results.cpc_classes.length },
        ].map((stat) => (
          <div
            key={stat.label}
            className="bg-white rounded-xl border border-gray-200 p-4 text-center"
          >
            <div className="text-2xl font-bold text-gray-900">{stat.value}</div>
            <div className="text-xs text-gray-500 mt-0.5">{stat.label}</div>
          </div>
        ))}
      </div>

      {/* Search details */}
      <div className="bg-white rounded-xl border border-gray-200 p-4 mb-6 text-sm">
        <p className="font-medium text-gray-700 mb-2">🔎 Detalji pretrage</p>
        <p className="text-gray-600 mb-1">
          <span className="font-medium">Ključne riječi: </span>
          {results.keywords.map((k) => (
            <span
              key={k}
              className="inline-block bg-gray-100 rounded px-1.5 py-0.5 mr-1 text-xs"
            >
              {k}
            </span>
          ))}
        </p>
        <p className="text-gray-600 mb-1">
          <span className="font-medium">CPC klase: </span>
          {results.cpc_classes.map((c) => (
            <span
              key={c}
              className="inline-block bg-blue-50 text-blue-700 rounded px-1.5 py-0.5 mr-1 text-xs"
            >
              {c}
            </span>
          ))}
        </p>
        <p className="text-gray-600">
          <span className="font-medium">Sažetak pretrage: </span>
          {results.search_summary}
        </p>
      </div>

      {/* Patent kartice ili poruka */}
      {total === 0 ? (
        <div className="text-center py-12 text-gray-500">
          <div className="text-4xl mb-3">🎉</div>
          <p className="text-lg font-medium text-gray-700">
            Nije pronađen visoko sličan patent!
          </p>
          <p className="text-sm mt-1">
            Nijedan od {results.total_found} analiziranih patenata nije dostigao
            75% sličnosti s tvojom idejom.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wide">
            🔴 Visoka sličnost (≥75%) — sortirano po sličnosti
          </h3>
          {results.similar_patents.map((patent, i) => (
            <PatentCard
              key={patent.patent_number || i}
              patent={patent}
              rank={i + 1}
            />
          ))}
        </div>
      )}

      {/* Disclaimer */}
      <div className="mt-8 bg-gray-50 border border-gray-200 rounded-xl p-4 text-xs text-gray-500">
        <p className="font-medium text-gray-600 mb-1">⚠️ Pravna napomena</p>
        <p>
          Ova pretraga je informativna i ne predstavlja pravni savjet o
          patentabilnosti tvoje ideje. Rezultati pokrivaju USPTO, EPO, WIPO i
          ostale baze putem Google Patents. Za preciznu analizu konzultiraj
          ovlaštenog patentnog zastupnika.
        </p>
      </div>

      <div className="mt-4 text-center">
        <button
          onClick={onNewSearch}
          className="bg-blue-600 hover:bg-blue-700 text-white font-semibold py-2.5 px-6 rounded-xl transition-colors"
        >
          🔍 Nova pretraga
        </button>
      </div>
    </div>
  );
}
