import request from './request'
import type { GenomeLocusResult, GenomeTrackSummary } from '../types/genome'

export const getGenomeTracks = () => request.get<GenomeTrackSummary[]>('/genome/tracks')
export const resolveGenomeLocus = (keyword: string) =>
  request.get<GenomeLocusResult>('/genome/locus', { params: { keyword } })
