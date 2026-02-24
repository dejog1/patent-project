import type { SearchResponse, SimilarPatent } from "../types/patent";

interface Props {
  results: SearchResponse;
  onNewSearch: () => void;
}

function SimilarityBadge({
  level,
  percent,
}: {
  level: string;
  percent: number;
}) {
  const config = {
    VISOKA: {
      bg: "bg-red-100",
      text: "text-red-800",
      border: "border-red-200",
      icon: "🔴",
      label: "High similarity",
    },
    SREDNJA: {
      bg: "bg-yellow-100",
      text: "text-yellow-800",
      border: "border-yellow-200",
      icon: "🟡",
      label: "Medium similarity",
    },
    NISKA: {
      bg: "bg-green-100",
      text: "text-green-800",
      border: "border-green-200",
      icon: "🟢",
      label: "Low similarity",
    },
  }[level] || {
    bg: "bg-gray-100",
    text: "text-gray-700",
    border: "border-gray-200",
    icon: "⚪",
    label: "Unknown",
  };

  return (
    <span
      className={`inline-flex items-center gap-1.5 text-xs font-semibold px-2.5 py-1 rounded-full border ${config.bg} ${config.text} ${config.border}`}
    >
      {config.icon} {config.label} · {percent}%
    </span>
  );
}

function PatentCard({ patent, rank }: { patent: SimilarPatent; rank: number }) {
  const borderColor =
    patent.similarity_level === "VISOKA"
      ? "border-red-300"
      : patent.similarity_level === "SREDNJA"
        ? "border-yellow-300"
        : "border-gray-200";

  return (
    <div
      className={`bg-white rounded-2xl border-2 ${borderColor} p-6 shadow-sm`}
    >
      <div className="flex items-start justify-between gap-4 mb-3">
        <div className="flex items-center gap-2">
          <span className="text-xs font-bold text-gray-400">#{rank}</span>
          <SimilarityBadge
            level={patent.similarity_level}
            percent={patent.similarity_percent}
          />
        </div>

        <a
          href={patent.uspto_link}
          target="_blank"
          rel="noopener noreferrer"
          className="text-xs text-blue-600 hover:underline shrink-0"
        >
          {patent.patent_number} ↗
        </a>
      </div>

      <h3 className="font-semibold text-gray-900 mb-1 leading-snug">
        {patent.title}
      </h3>

      <div className="flex flex-wrap gap-x-4 gap-y-0.5 text-xs text-gray-500 mb-3">
        {patent.assignee && <span>🏢 {patent.assignee}</span>}
        {patent.publication_date && <span>📅 {patent.publication_date}</span>}
      </div>

      {patent.abstract && (
        <p className="text-sm text-gray-600 mb-4 line-clamp-3">
          {patent.abstract}
        </p>
      )}

      {/* AI analysis */}
      <div className="bg-blue-50 rounded-xl p-4 mb-3">
        <p className="text-xs font-medium text-blue-700 mb-1">
          🤖 AI similarity analysis
        </p>
        <p className="text-sm text-blue-900">{patent.explanation}</p>
      </div>

      <div className="grid grid-cols-2 gap-3">
        {patent.overlapping_features.length > 0 && (
          <div>
            <p className="text-xs font-medium text-green-700 mb-1">
              ✅ Overlaps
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
            <p className="text-xs font-medium text-gray-500 mb-1">
              ❌ Differences
            </p>
            <ul className="text-xs text-gray-600 space-y-0.5">
              {patent.differences.slice(0, 3).map((d, i) => (
                <li key={i}>• {d}</li>
              ))}
            </ul>
          </div>
        )}
      </div>

      <a
        href={patent.uspto_link}
        target="_blank"
        rel="noopener noreferrer"
        className="mt-4 inline-block text-xs text-blue-600 hover:underline"
      >
        View the full patent on Google Patents →
      </a>
    </div>
  );
}

export default function SearchResults({ results, onNewSearch }: Props) {
  const high = results.similar_patents.filter(
    (p) => p.similarity_level === "VISOKA",
  );
  const mid = results.similar_patents.filter(
    (p) => p.similarity_level === "SREDNJA",
  );
  const low = results.similar_patents.filter(
    (p) => p.similarity_level === "NISKA",
  );

  return (
    <div>
      {/* New search button */}
      <button
        onClick={onNewSearch}
        className="mb-6 flex items-center gap-2 text-sm text-gray-600 hover:text-blue-600 transition-colors"
      >
        ← New search
      </button>

      {/* Status banner */}
      <div
        className={`rounded-2xl p-5 mb-6 border-2 ${
          results.has_high_similarity
            ? "bg-red-50 border-red-300"
            : results.similar_patents.length === 0
              ? "bg-green-50 border-green-300"
              : "bg-yellow-50 border-yellow-300"
        }`}
      >
        <p
          className={`font-semibold text-lg mb-1 ${
            results.has_high_similarity
              ? "text-red-800"
              : results.similar_patents.length === 0
                ? "text-green-800"
                : "text-yellow-800"
          }`}
        >
          {results.has_high_similarity
            ? "⚠️ Similar patents found!"
            : results.similar_patents.length === 0
              ? "✅ No similar patent found"
              : "ℹ️ Partially similar patents found"}
        </p>
        <p className="text-sm text-gray-700">{results.message}</p>
      </div>

      {/* Search stats */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-6">
        {[
          { label: "Found in USPTO", value: results.total_found },
          { label: "Similar patents", value: results.similar_patents.length },
          { label: "High similarity", value: high.length },
          { label: "Keywords", value: results.keywords.length },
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
        <p className="font-medium text-gray-700 mb-2">📊 Search details</p>

        <p className="text-gray-600 mb-1">
          <span className="font-medium">Keywords:</span>{" "}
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
          <span className="font-medium">CPC classes:</span>{" "}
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
          <span className="font-medium">Search goal:</span>{" "}
          {results.search_summary}
        </p>
      </div>

      {/* Results */}
      {results.similar_patents.length === 0 ? (
        <div className="text-center py-12 text-gray-500">
          <div className="text-4xl mb-3">🎉</div>
          <p className="text-lg font-medium text-gray-700">
            No similar patents were found!
          </p>
          <p className="text-sm mt-1">
            Your idea may not be patented in the analyzed USPTO patent set.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {[
            { list: high, label: "🔴 High similarity (≥70%)" },
            { list: mid, label: "🟡 Medium similarity (40–69%)" },
            { list: low, label: "🟢 Low similarity (30–39%)" },
          ].map(({ list, label }) =>
            list.length > 0 ? (
              <div key={label}>
                <h3 className="text-sm font-semibold text-gray-500 mb-3 uppercase tracking-wide">
                  {label}
                </h3>
                <div className="space-y-4">
                  {list.map((patent) => (
                    <PatentCard
                      key={patent.patent_number}
                      patent={patent}
                      rank={results.similar_patents.indexOf(patent) + 1}
                    />
                  ))}
                </div>
              </div>
            ) : null,
          )}
        </div>
      )}

      {/* Footer disclaimer */}
      <div className="mt-8 bg-gray-50 border border-gray-200 rounded-xl p-4 text-xs text-gray-500">
        <p className="font-medium text-gray-600 mb-1">⚠️ Legal disclaimer</p>
        <p>
          This search is for informational purposes only and does not constitute
          legal advice regarding the patentability of your idea. Results are
          limited to the USPTO (U.S.) patent database and may be incomplete. For
          a precise and comprehensive analysis, consult a qualified patent
          attorney.
        </p>
      </div>

      <div className="mt-4 text-center">
        <button
          onClick={onNewSearch}
          className="bg-blue-600 hover:bg-blue-700 text-white font-semibold py-2.5 px-6 rounded-xl transition-colors"
        >
          🔍 New search
        </button>
      </div>
    </div>
  );
}
