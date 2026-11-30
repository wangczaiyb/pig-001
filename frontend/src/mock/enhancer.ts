import type { Enhancer } from '../types'

export const enhancerMock: Enhancer[] = [
  { enh_id: 'PERE000001', chr: 'chr1', start_pos: 1284500, end_pos: 1285320, length: 820, tissue_count: 8, tsi: .82, confidence: .96, category: 'Tissue-specific', target_genes: ['IGF2', 'H19', 'INSR'] },
  { enh_id: 'PERE000002', chr: 'chr2', start_pos: 4876210, end_pos: 4876960, length: 750, tissue_count: 14, tsi: .61, confidence: .91, category: 'Broadly active', target_genes: ['MYOD1', 'MYOG', 'MEF2C'] },
  { enh_id: 'PERE000003', chr: 'chr4', start_pos: 8941200, end_pos: 8942140, length: 940, tissue_count: 5, tsi: .89, confidence: .88, category: 'Tissue-specific', target_genes: ['PPARG', 'FABP4', 'CEBPA'] },
  { enh_id: 'PERE000004', chr: 'chr6', start_pos: 2210670, end_pos: 2211350, length: 680, tissue_count: 11, tsi: .68, confidence: .84, category: 'Broadly active', target_genes: ['STAT3', 'SOCS3', 'IL6R'] },
  { enh_id: 'PERE000005', chr: 'chr7', start_pos: 5639010, end_pos: 5640130, length: 1120, tissue_count: 3, tsi: .93, confidence: .98, category: 'Super-enhancer', target_genes: ['SOX9', 'COL2A1', 'ACAN'] },
  { enh_id: 'PERE000006', chr: 'chr9', start_pos: 7612400, end_pos: 7613130, length: 730, tissue_count: 7, tsi: .77, confidence: .86, category: 'Tissue-specific', target_genes: ['LEP', 'LEPR', 'JAK2'] },
  { enh_id: 'PERE000007', chr: 'chr11', start_pos: 3265800, end_pos: 3266440, length: 640, tissue_count: 17, tsi: .49, confidence: .81, category: 'Broadly active', target_genes: ['ACTB', 'GAPDH', 'RPLP0'] },
  { enh_id: 'PERE000008', chr: 'chr13', start_pos: 9984100, end_pos: 9985080, length: 980, tissue_count: 6, tsi: .85, confidence: .94, category: 'Tissue-specific', target_genes: ['ESR1', 'PGR', 'FOXA1'] }
]
