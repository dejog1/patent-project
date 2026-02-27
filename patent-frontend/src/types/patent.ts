export interface SimilarPatent {
  patent_number: string;
  title: string;
  abstract?: string;
  assignee?: string;
  publication_date?: string;
  similarity_percent: number;
  similarity_level: string;
  explanation: string;
  overlapping_features: string[];
  differences: string[];
  uspto_link: string;
  source?: string; // "USPTO" or "EPO"
}

export interface SearchResponse {
  description: string;
  keywords: string[];
  cpc_classes: string[];
  search_summary: string;
  total_found: number;
  similar_patents: SimilarPatent[];
  has_high_similarity: boolean;
  message: string;
  source?: string; // "uspto", "epo", or "both"
}
