import type { Gene } from '../types'

export const geneMock: Gene[] = [
  { gene_id: 'ENSSSCG000000001', gene_name: 'IGF2', chr: 'chr2', start_pos: 1486200, end_pos: 1519800, strand: '+', gene_type: 'protein_coding', transcript_count: 6, enhancer_count: 18 },
  { gene_id: 'ENSSSCG000000002', gene_name: 'MYOD1', chr: 'chr2', start_pos: 4879100, end_pos: 4893300, strand: '-', gene_type: 'protein_coding', transcript_count: 4, enhancer_count: 12 },
  { gene_id: 'ENSSSCG000000003', gene_name: 'PPARG', chr: 'chr13', start_pos: 8945100, end_pos: 9027600, strand: '+', gene_type: 'protein_coding', transcript_count: 8, enhancer_count: 21 },
  { gene_id: 'ENSSSCG000000004', gene_name: 'H19', chr: 'chr2', start_pos: 1521400, end_pos: 1523900, strand: '-', gene_type: 'lncRNA', transcript_count: 3, enhancer_count: 9 },
  { gene_id: 'ENSSSCG000000005', gene_name: 'SOX9', chr: 'chr12', start_pos: 5634200, end_pos: 5662800, strand: '+', gene_type: 'protein_coding', transcript_count: 5, enhancer_count: 16 },
  { gene_id: 'ENSSSCG000000006', gene_name: 'MALAT1', chr: 'chr7', start_pos: 7615100, end_pos: 7623800, strand: '-', gene_type: 'lncRNA', transcript_count: 2, enhancer_count: 7 }
]
