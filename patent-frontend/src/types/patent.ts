// src/types/patent.ts
// Mora odgovarati app/schemas/patent.py na backendu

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
  // Direktan PDF link (Google Patents → patentimages.storage.googleapis.com)
  uspto_link: string;
  // Baza: "USPTO" | "EPO" | "WIPO" | "DPMA" | "JPO" | "CNIPA" | ...
  source?: string;
  database?: string; // alias za source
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
  source?: string;
}
