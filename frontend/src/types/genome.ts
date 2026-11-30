export interface IgvTrackConfig {
  key: string
  name: string
  type: string
  format?: string
  url?: string
  displayMode?: string
  color?: string
  height?: number
  description?: string
  enabled?: boolean
  [key: string]: unknown
}

export interface GenomeTrackSummary {
  key: string
  name: string
  type: string
  enabled: boolean
}

export interface GenomeLocusResult {
  keyword: string
  locus: string
  type: 'gene' | 'enhancer' | 'coordinate' | 'unknown'
}

export interface TrackClickPayload {
  track?: { name?: string; id?: string }
  popupData?: Array<{ name: string; value: unknown }>
}
