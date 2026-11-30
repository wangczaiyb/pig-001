export interface Enhancer {
  enh_id: string; chr: string; start_pos: number; end_pos: number; length: number
  tissue_count: number; tsi: number; confidence: number; category: string; target_genes: string[]
}

export interface Gene {
  gene_id: string; gene_name: string; chr: string; start_pos: number; end_pos: number
  strand: string; gene_type: string; transcript_count: number; enhancer_count: number
}

export interface Annotation {
  enh_id: string; tissue: string; cpg_count: number; snp_count: number; te_type: string
  is_super_enhancer: boolean; tfbs_count: number; confidence: number
  chr: string; start_pos: number; end_pos: number
}

export interface NetworkNodeData {
  id: string; label: string; type: string; entity_id: string; tissue: string; description: string
}

export interface NetworkEdgeData {
  id: string; source: string; target: string; type: string; score: number; confidence: number
}

export interface DownloadItem {
  key: string; name: string; category: string; format: string; description: string; updated_at: string; size: string; record_count: number
}

export interface AuthUser {
  user_id: number
  username: string
  real_name: string | null
  email: string | null
  phone: string | null
  organization: string | null
  user_type: 'admin' | 'teacher' | 'student' | 'visitor'
  roles: string[]
  permissions: string[]
  status: string
  avatar_url?: string | null
  bio?: string | null
  research_direction?: string | null
  last_login_at?: string | null
  last_login_ip?: string | null
  created_at?: string | null
  updated_at?: string | null
}

export interface Paginated<T> {
  total: number
  page: number
  page_size: number
  items: T[]
}
