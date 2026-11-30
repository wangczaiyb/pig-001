import request from './request'
import type {
  DataTypeInfo,
  DictionaryRecord,
  FieldMapping,
  FieldTemplate,
  ImportErrorRecord,
  ImportJob,
  PreviewResult,
  UploadResult,
  ValidationResult
} from '../types/dataManagement'

export const getDataTypes = () => request.get<DataTypeInfo[]>('/admin/data/types')
export const getTemplates = (dataType: string) =>
  request.get<FieldTemplate[]>('/admin/data/templates', { params: { data_type: dataType } })
export const downloadTemplate = (dataType: string, format: 'csv' | 'tsv' | 'bed') =>
  request.get('/admin/data/templates/download', { params: { data_type: dataType, format }, responseType: 'blob' })
export const uploadDataFile = (formData: FormData) =>
  request.post<UploadResult>('/admin/data/upload', formData)
export const validateJob = (jobId: number) =>
  request.post<ValidationResult>(`/admin/data/jobs/${jobId}/validate`)
export const updateJobMapping = (jobId: number, mappings: FieldMapping[]) =>
  request.put<ImportJob>(`/admin/data/jobs/${jobId}/mapping`, { mappings })
export const getJobPreview = (jobId: number) =>
  request.get<PreviewResult>(`/admin/data/jobs/${jobId}/preview`)
export const submitJob = (jobId: number) =>
  request.post<ImportJob>(`/admin/data/jobs/${jobId}/submit`)
export const confirmJob = (jobId: number, confirmation?: string) =>
  request.post(`/admin/data/jobs/${jobId}/confirm`, { confirmation: confirmation || null })
export const cancelJob = (jobId: number) =>
  request.post<ImportJob>(`/admin/data/jobs/${jobId}/cancel`)
export const getJobs = (params?: Record<string, unknown>) =>
  request.get<{ total: number; page: number; page_size: number; items: ImportJob[] }>('/admin/data/jobs', { params })
export const getJobDetail = (jobId: number) =>
  request.get<ImportJob>(`/admin/data/jobs/${jobId}`)
export const getJobErrors = (jobId: number) =>
  request.get<ImportErrorRecord[]>(`/admin/data/jobs/${jobId}/errors`)
export const downloadJobErrors = (jobId: number) =>
  request.get(`/admin/data/jobs/${jobId}/errors/download`, { responseType: 'blob' })
export const downloadOriginalFile = (jobId: number) =>
  request.get(`/admin/data/jobs/${jobId}/file`, { responseType: 'blob' })
export const getVersions = (params?: Record<string, unknown>) =>
  request.get(`/admin/data/versions`, { params })
export const rollbackVersion = (versionId: number, confirmation: string) =>
  request.post(`/admin/data/versions/${versionId}/rollback`, { confirmation })
export const getDictionary = (params?: Record<string, unknown>) =>
  request.get<DictionaryRecord[]>('/admin/data/dictionary', { params })
