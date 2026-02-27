import type { SearchResponse, SimilarPatent } from "../types/patent";

interface Props {
  results: SearchResponse;
  onNewSearch: () => void;
}

function SourceBadge({ source }: { source?: string }) {
  if (source === "EPO") {
    return (
      <span className="inline-flex items-center gap-1 text-xs font-semibold px-2 py-0.5 rounded-full bg-orange-100 text-orange-700 border border-orange-200">
        🇪🇺 EPO
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 text-xs font-semibold px-2 py-0.5 rounded-full bg-blue-100 text-blue-700 border border-blue-200">
      🇺🇸 USPTO
    </span>
  );
}

function PatentCard({ patent, rank }: { patent: SimilarPatent; rank: number }) {
  const isEPO = patent.source === "EPO";
  const linkLabel = isEPO
    ? "View full patent on Espacenet →"
    : "View full patent on USPTO →";

  return (
    <div
      className={`bg-white rounded-2xl border-2 p-6 shadow-sm ${isEPO ? "border-orange-300" : "border-red-300"}`}
    >
      <div className="flex items-start justify-between gap-4 mb-3">
        <div className="flex items-center gap-2 flex-wrap">
          <span className="text-xs font-bold text-gray-400">#{rank}</span>
          <span className="inline-flex items-center gap-1.5 text-xs font-semibold px-2.5 py-1 rounded-full border bg-red-100 text-red-800 border-red-200">
            🔴 High Similarity · {patent.similarity_percent}%
          </span>
          <SourceBadge source={patent.source} />
        </div>
        <span className="text-xs text-gray-400 shrink-0">
          {patent.patent_number}
        </span>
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

      <div className="bg-blue-50 rounded-xl p-4 mb-3">
        <p className="text-xs font-medium text-blue-700 mb-1">
          🤖 AI Similarity Analysis
        </p>
        <p className="text-sm text-blue-900">{patent.explanation}</p>
      </div>

      <div className="grid grid-cols-2 gap-3">
        {patent.overlapping_features.length > 0 && (
          <div>
            <p className="text-xs font-medium text-green-700 mb-1">
              ✅ Overlapping Features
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
        {linkLabel}
      </a>
    </div>
  );
}

export default function SearchResults({ results, onNewSearch }: Props) {
  const total = results.similar_patents.length;
  const usptoCount = results.similar_patents.filter(
    (p) => p.source !== "EPO",
  ).length;
  const epoCount = results.similar_patents.filter(
    (p) => p.source === "EPO",
  ).length;

  return (
    <div>
      <button
        onClick={onNewSearch}
        className="mb-6 flex items-center gap-2 text-sm text-gray-600 hover:text-blue-600 transition-colors"
      >
        ← New Search
      </button>

      {/* Status banner */}
      <div
        className={`rounded-2xl p-5 mb-6 border-2 ${total === 0 ? "bg-green-50 border-green-300" : "bg-red-50 border-red-300"}`}
      >
        <p
          className={`font-semibold text-lg mb-1 ${total === 0 ? "text-green-800" : "text-red-800"}`}
        >
          {total === 0
            ? "✅ No highly similar patents found"
            : `⚠️ Found ${total} highly similar patent(s)!`}
        </p>
        <p className="text-sm text-gray-700">{results.message}</p>
        {total > 0 && (
          <div className="flex gap-3 mt-2">
            {usptoCount > 0 && (
              <span className="inline-flex items-center gap-1 text-xs font-semibold px-2.5 py-1 rounded-full bg-blue-100 text-blue-700 border border-blue-200">
                🇺🇸 USPTO: {usptoCount}
              </span>
            )}
            {epoCount > 0 && (
              <span className="inline-flex items-center gap-1 text-xs font-semibold px-2.5 py-1 rounded-full bg-orange-100 text-orange-700 border border-orange-200">
                🇪🇺 EPO: {epoCount}
              </span>
            )}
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
        <p className="font-medium text-gray-700 mb-2">🔎 Search Details</p>
        <p className="text-gray-600 mb-1">
          <span className="font-medium">Keywords: </span>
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
          <span className="font-medium">CPC Classes: </span>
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
          <span className="font-medium">Search summary: </span>
          {results.search_summary}
        </p>
      </div>

      {/* Results */}
      {total === 0 ? (
        <div className="text-center py-12 text-gray-500">
          <div className="text-4xl mb-3">🎉</div>
          <p className="text-lg font-medium text-gray-700">
            No highly similar patents found!
          </p>
          <p className="text-sm mt-1">
            None of the {results.total_found} analyzed patents (USPTO + EPO)
            reached 75% similarity with your idea.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wide">
            🔴 High Similarity (≥75%) — sorted by similarity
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

      <div className="mt-8 bg-gray-50 border border-gray-200 rounded-xl p-4 text-xs text-gray-500">
        <p className="font-medium text-gray-600 mb-1">⚠️ Legal Disclaimer</p>
        <p>
          This search is informational and does not constitute legal advice on
          the patentability of your idea. Results cover USPTO (US patents) and
          EPO (European & international patents). For a precise analysis,
          consult a licensed patent attorney.
        </p>
      </div>

      <div className="mt-4 text-center">
        <button
          onClick={onNewSearch}
          className="bg-blue-600 hover:bg-blue-700 text-white font-semibold py-2.5 px-6 rounded-xl transition-colors"
        >
          🔍 New Search
        </button>
      </div>
    </div>
  );
}
