import type { IgvTrackConfig } from '../types/genome'

const annotationTrack = (
  key: string,
  name: string,
  url: string,
  color: string,
  description: string,
  height = 58
): IgvTrackConfig => ({
  key,
  name,
  type: 'annotation',
  format: 'bed',
  url,
  color,
  displayMode: 'EXPANDED',
  height,
  description,
  enabled: true
})

export const geneAnnotationTrack = annotationTrack(
  'genes', 'Gene Annotation', '/mock_tracks/mock_genes.bed', '#202629', 'Gene and transcript loci'
)
export const enhancerTrack = annotationTrack(
  'enhancers', 'Enhancer', '/mock_tracks/mock_enhancers.bed', '#111111', 'Candidate enhancer regions'
)
export const ernaTrack = annotationTrack(
  'erna', 'eRNA Expression', '/mock_tracks/mock_erna.bed', '#53615f', 'Simulated eRNA expression annotations', 48
)
export const atacTrack = annotationTrack(
  'atac', 'ATAC-seq', '/mock_tracks/mock_atac.bed', '#6e7778', 'Simulated chromatin accessibility annotations', 48
)
export const h3k27acTrack = annotationTrack(
  'h3k27ac', 'H3K27ac', '/mock_tracks/mock_h3k27ac.bed', '#3f4c4a', 'Simulated active-enhancer marks', 48
)
export const h3k4me1Track = annotationTrack(
  'h3k4me1', 'H3K4me1', '/mock_tracks/mock_h3k4me1.bed', '#89908f', 'Simulated enhancer-associated histone marks', 48
)
export const tfbsTrack = annotationTrack(
  'tfbs', 'TFBS', '/mock_tracks/mock_tfbs.bed', '#31383b', 'Transcription factor binding sites', 50
)
export const snpEqtlTrack = annotationTrack(
  'snp_eqtl', 'SNP / eQTL', '/mock_tracks/mock_snps.bed', '#606668', 'Variant and eQTL loci', 50
)

export const mockGenomeTracks: IgvTrackConfig[] = [
  geneAnnotationTrack,
  enhancerTrack,
  ernaTrack,
  atacTrack,
  h3k27acTrack,
  h3k4me1Track,
  tfbsTrack,
  snpEqtlTrack
]

export const mockLocusMap: Record<string, string> = {
  GENEA: 'chr1:100000-120000',
  ENHANCERA: 'chr1:100000-120000',
  IGF2: 'chr2:1484000-1528000',
  MYOD1: 'chr2:4876000-4895000',
  PPARG: 'chr13:8930000-9040000',
  PERE000001: 'chr1:1274500-1295320',
  PERE000002: 'chr2:4866210-4886960',
  PERE000003: 'chr4:8931200-8952140'
}

// TODO: 准备好真实参考文件后，将 IgvBrowser 的 genome 参数切换到此配置。
export const pigGenomeConfig = {
  id: 'susScr11',
  name: 'Sus scrofa 11.1',
  fastaURL: '/genomes/Sus_scrofa.Sscrofa11.1.dna.toplevel.fa',
  indexURL: '/genomes/Sus_scrofa.Sscrofa11.1.dna.toplevel.fa.fai',
  cytobandURL: '',
  tracks: []
}
