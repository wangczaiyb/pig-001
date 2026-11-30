import type { Annotation } from '../types'

export const annotationMock: Annotation[] = [
  { enh_id: 'PERE000001', chr:'chr1', start_pos:100, end_pos:200, tissue: 'Skeletal muscle', cpg_count: 12, snp_count: 4, te_type: 'LINE', is_super_enhancer: false, tfbs_count: 18, confidence: .96 },
  { enh_id: 'PERE000002', chr:'chr2', start_pos:200, end_pos:300, tissue: 'Heart', cpg_count: 8, snp_count: 2, te_type: 'SINE', is_super_enhancer: false, tfbs_count: 11, confidence: .91 },
  { enh_id: 'PERE000003', chr:'chr3', start_pos:300, end_pos:400, tissue: 'Adipose', cpg_count: 19, snp_count: 7, te_type: 'LTR', is_super_enhancer: true, tfbs_count: 32, confidence: .88 },
  { enh_id: 'PERE000004', chr:'chr4', start_pos:400, end_pos:500, tissue: 'Liver', cpg_count: 6, snp_count: 3, te_type: 'DNA', is_super_enhancer: false, tfbs_count: 9, confidence: .84 },
  { enh_id: 'PERE000005', chr:'chr5', start_pos:500, end_pos:600, tissue: 'Cartilage', cpg_count: 23, snp_count: 5, te_type: 'LINE', is_super_enhancer: true, tfbs_count: 41, confidence: .98 },
  { enh_id: 'PERE000006', chr:'chr6', start_pos:600, end_pos:700, tissue: 'Hypothalamus', cpg_count: 10, snp_count: 6, te_type: 'SINE', is_super_enhancer: false, tfbs_count: 16, confidence: .86 }
]
