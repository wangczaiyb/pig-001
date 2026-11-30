import type { NetworkEdgeData, NetworkNodeData } from '../types'

export const networkNodes: NetworkNodeData[] = [
  { id: 'n1', label: 'PPARG', type: 'TF', entity_id: 'TF-P0001', tissue: 'Adipose', description: 'Adipogenesis-associated transcription factor (demonstration)' },
  { id: 'n2', label: 'eRNA-038', type: 'eRNA', entity_id: 'ERNA00038', tissue: 'Adipose', description: 'Enhancer-derived transcription signal (demonstration)' },
  { id: 'n3', label: 'PERE000003', type: 'Enhancer', entity_id: 'PERE000003', tissue: 'Adipose', description: 'Adipose-specific candidate enhancer (demonstration)' },
  { id: 'n4', label: 'FABP4', type: 'Gene', entity_id: 'ENSSSCG00004', tissue: 'Adipose', description: 'Candidate target gene (demonstration)' },
  { id: 'n5', label: 'FABP4-201', type: 'Transcript', entity_id: 'ENSST000201', tissue: 'Adipose', description: 'Candidate transcript (demonstration)' },
  { id: 'n6', label: 'rsMock103', type: 'SNP', entity_id: 'rsMock103', tissue: 'Adipose', description: 'Simulated variant locus' },
  { id: 'n7', label: 'CEBPA', type: 'TF', entity_id: 'TF-C0002', tissue: 'Adipose', description: 'Co-regulatory factor (demonstration)' }
]

export const networkEdges: NetworkEdgeData[] = [
  { id: 'e1', source: 'n1', target: 'n2', type: 'TF-eRNA', score: .91, confidence: .93 },
  { id: 'e2', source: 'n2', target: 'n4', type: 'eRNA-Gene', score: .84, confidence: .88 },
  { id: 'e3', source: 'n1', target: 'n4', type: 'TF-Gene', score: .89, confidence: .90 },
  { id: 'e4', source: 'n3', target: 'n5', type: 'Enhancer-Transcript', score: .87, confidence: .92 },
  { id: 'e5', source: 'n3', target: 'n6', type: 'Enhancer-SNP', score: .78, confidence: .81 },
  { id: 'e6', source: 'n7', target: 'n2', type: 'TF-eRNA', score: .82, confidence: .85 },
  { id: 'e7', source: 'n3', target: 'n2', type: 'Enhancer-eRNA', score: .94, confidence: .96 }
]
