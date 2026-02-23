export interface SimilarPatent {
  patent_number: string
  title: string
  abstract: string | null
  assignee: string | null
  publication_date: string | null
  similarity_percent: number
  similarity_level: 'VISOKA' | 'SREDNJA' | 'NISKA'
  explanation: string
  overlapping_features: string[]
  differences: string[]
  uspto_link: string
}

export interface SearchResponse {
  description: string
  keywords: string[]
  cpc_classes: string[]
  search_summary: string
  total_found: number
  similar_patents: SimilarPatent[]
  has_high_similarity: boolean
  message: string
}
