export interface DataTypeInfo {
  key: string
  name: string
  target_table: string
  description: string
  scope_options: string[]
}

export interface FieldTemplate {
  template_id?: number | null
  data_type: string
  target_table: string
  field_name: string
  field_name_cn: string
  data_type_sql: string
  is_required: boolean
  is_primary_key: boolean
  is_foreign_key: boolean
  example_value?: string | null
  description?: string | null
  sort_order: number
}

export interface FieldMapping {
  source_field: string
  target_field: string | null
  is_required: boolean
  description?: string | null
}

export interface UploadResult {
  file_id: number
  job_id: number
  filename: string
  file_size: number
  file_format: string
  headers: string[]
  preview_rows: Array<Record<string, unknown>>
  total_rows: number
  field_mapping: FieldMapping[]
}

export interface ValidationCheck {
  key: string
  label: string
  status: 'passed' | 'failed' | 'warning'
  message: string
}

export interface ValidationResult {
  job_id: number
  status: string
  total_rows: number
  valid_rows: number
  error_rows: number
  checks: ValidationCheck[]
}

export interface ImportJob {
  job_id: number
  job_name: string
  data_type: string
  target_table: string
  update_mode: string
  update_scope_type?: string | null
  update_scope_value?: string | null
  file_id?: number | null
  filename?: string | null
  file_size: number
  total_rows: number
  valid_rows: number
  error_rows: number
  imported_rows: number
  skipped_rows: number
  field_mapping: FieldMapping[]
  validation_summary: Record<string, unknown>
  status: string
  created_by: number
  created_by_name?: string | null
  confirmed_by?: number | null
  started_at?: string | null
  finished_at?: string | null
  message?: string | null
  created_at: string
  updated_at: string
}

export interface PreviewResult {
  job_id: number
  headers: string[]
  rows: Array<Record<string, unknown>>
  total_rows: number
  valid_rows: number
  error_rows: number
  error_row_numbers: number[]
}

export interface ImportErrorRecord {
  error_id: number
  job_id: number
  row_number: number
  field_name?: string | null
  error_type: string
  error_message: string
  raw_value?: string | null
  created_at: string
}

export interface DataVersion {
  version_id: number
  version_no: string
  data_type: string
  target_tables: string
  update_mode: string
  update_scope_type?: string | null
  update_scope_value?: string | null
  inserted_rows: number
  updated_rows: number
  deleted_rows: number
  is_current: boolean
  job_id?: number | null
  created_by: number
  created_by_name?: string | null
  description?: string | null
  state: 'active' | 'rolled_back' | 'rollback'
  rollback_of_version_id?: number | null
  created_at: string
}

export interface DictionaryRecord {
  dict_id: number
  module_name: string
  table_name: string
  table_name_cn: string
  field_name: string
  field_name_cn: string
  data_type_sql: string
  is_primary_key: boolean
  is_foreign_key: boolean
  is_required: boolean
  example_value?: string | null
  description?: string | null
}
