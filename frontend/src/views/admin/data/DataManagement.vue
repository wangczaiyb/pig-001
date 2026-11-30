<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox, type UploadFile, type UploadUserFile } from 'element-plus'
import { Document, Download, Refresh, UploadFilled } from '@element-plus/icons-vue'
import { useAuthStore } from '../../../stores/auth'
import {
  cancelJob, confirmJob, downloadJobErrors, downloadOriginalFile, downloadTemplate, getDataTypes,
  getDictionary, getJobDetail, getJobErrors, getJobPreview, getJobs, getTemplates,
  getVersions, rollbackVersion, submitJob, updateJobMapping, uploadDataFile, validateJob
} from '../../../api/dataManagement'
import type {
  DataTypeInfo, DataVersion, DictionaryRecord, FieldMapping, FieldTemplate,
  ImportErrorRecord, ImportJob, ValidationCheck
} from '../../../types/dataManagement'

const auth = useAuthStore()
const activeTab = ref('import')
const loading = ref(false)
const dataTypes = ref<DataTypeInfo[]>([])
const currentJobId = ref<number | null>(null)
const currentJobStatus = ref('')
const fileList = ref<UploadUserFile[]>([])
const selectedFile = ref<File | null>(null)
const previewHeaders = ref<string[]>([])
const previewRows = ref<Array<Record<string, unknown>>>([])
const previewErrorRows = ref<number[]>([])
const fieldMappings = ref<FieldMapping[]>([])
const mappingTemplates = ref<FieldTemplate[]>([])
const validationChecks = ref<ValidationCheck[]>([])
const previewStats = reactive({ total: 0, valid: 0, errors: 0 })
const jobs = ref<ImportJob[]>([])
const jobTotal = ref(0)
const versions = ref<DataVersion[]>([])
const versionTotal = ref(0)
const errors = ref<ImportErrorRecord[]>([])
const templates = ref<FieldTemplate[]>([])
const dictionary = ref<DictionaryRecord[]>([])
const selectedErrorJob = ref<number | null>(null)
const templateDataType = ref('enhancer_basic')
const templateFormat = ref<'csv' | 'tsv' | 'bed'>('csv')

const form = reactive({
  data_type: 'enhancer_basic',
  update_mode: 'append',
  update_scope_type: 'all',
  update_scope_value: ''
})
const jobFilters = reactive({ data_type: '', status: '', page: 1, page_size: 20 })
const versionFilters = reactive({ data_type: '', page: 1, page_size: 20 })
const dictionaryFilters = reactive({ module_name: '', table_name: '', keyword: '' })

const canConfirm = computed(() => auth.hasRole(['super_admin', 'admin']))
const isSuperAdmin = computed(() => auth.hasRole('super_admin'))
const selectedType = computed(() => dataTypes.value.find(item => item.key === form.data_type))
const scopeOptions = computed(() => selectedType.value?.scope_options || ['all'])
const supportsTissueScope = computed(() => scopeOptions.value.includes('tissue_id'))
const isTissueBatch = computed(() => form.update_scope_type === 'tissue_id')
const errorJobs = computed(() => jobs.value.filter(job => job.error_rows > 0))
const displayedHeaders = computed(() => previewHeaders.value.slice(0, 10))

const statusNames: Record<string, string> = {
  uploaded: 'Uploaded', validating: 'Validating', validated: 'Validated',
  validation_failed: 'Validation Failed', pending_confirm: 'Pending Approval', importing: 'Importing',
  completed: 'Completed', failed: 'Import Failed', cancelled: 'Cancelled'
}
const statusTypes: Record<string, string> = {
  uploaded: 'info', validating: 'warning', validated: 'success', validation_failed: 'danger',
  pending_confirm: 'warning', importing: 'warning', completed: 'success', failed: 'danger', cancelled: 'info'
}
const updateModeNames: Record<string, string> = {
  append: 'Append', upsert: 'Upsert by Unique Key', replace_scope: 'Replace Scope', full_replace: 'Full Replacement', rollback: 'Version Rollback'
}
const scopeNames: Record<string, string> = {
  all: 'All Records', tissue_id: 'Specified Tissue', chr: 'Specified Chromosome', enh_id: 'Specified Enhancer ID',
  gene_id: 'Specified Gene ID', transcript_id: 'Specified Transcript ID', genome_version: 'Specified Assembly',
  edge_type: 'Specified Relationship Type', node_type: 'Specified Node Type', node_id: 'Specified Node ID', edge_id: 'Specified Edge ID',
  srr_id: 'Specified Sample ID', mirna: 'Specified miRNA'
}
const errorTypeNames: Record<string, string> = {
  missing_required_field: 'Missing Required Field', invalid_type: 'Invalid Data Type',
  duplicate_primary_key: 'Duplicate Primary Key', foreign_key_not_found: 'Foreign Key Not Found',
  database_duplicate: 'Unique Key Already Exists', duplicate_mapping: 'Duplicate Field Mapping',
  invalid_coordinate: 'Invalid Coordinate', invalid_enum: 'Invalid Enumerated Value', empty_value: 'Required Value Missing',
  scope_mismatch: 'Tissue Scope Mismatch',
  unknown_error: 'Unknown Error'
}

function typeName(key: string) {
  return dataTypes.value.find(item => item.key === key)?.name || key
}
function fmt(value?: string | null) {
  return value ? new Date(value).toLocaleString('en-GB', { hour12: false }) : '—'
}
function fileSize(bytes = 0) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(2)} MB`
}
function saveBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  URL.revokeObjectURL(url)
}
function handleFileChange(file: UploadFile) {
  selectedFile.value = file.raw || null
}
function handleFileRemove() {
  selectedFile.value = null
}
async function onDataTypeChange() {
  if (!scopeOptions.value.includes(form.update_scope_type)) form.update_scope_type = 'all'
  form.update_scope_value = ''
  clearCurrentResult()
  templateDataType.value = form.data_type
  mappingTemplates.value = (await getTemplates(form.data_type)).data
}
function clearCurrentResult() {
  currentJobId.value = null
  currentJobStatus.value = ''
  previewHeaders.value = []
  previewRows.value = []
  previewErrorRows.value = []
  fieldMappings.value = []
  validationChecks.value = []
  Object.assign(previewStats, { total: 0, valid: 0, errors: 0 })
}

async function loadDataTypes() {
  const { data } = await getDataTypes()
  dataTypes.value = data
}
async function upload() {
  if (!selectedFile.value) return ElMessage.warning('Select a CSV, TSV, BED, or JSON file first.')
  if (selectedFile.value.size > 200 * 1024 * 1024) return ElMessage.warning('The file must not exceed 200 MB.')
  if (form.update_scope_type !== 'all' && !form.update_scope_value.trim()) return ElMessage.warning('Enter a value for the selected update scope.')
  const body = new FormData()
  body.append('file', selectedFile.value)
  body.append('data_type', form.data_type)
  body.append('update_mode', form.update_mode)
  body.append('update_scope_type', form.update_scope_type)
  body.append('update_scope_value', form.update_scope_value)
  loading.value = true
  try {
    const { data } = await uploadDataFile(body)
    currentJobId.value = data.job_id
    currentJobStatus.value = 'uploaded'
    previewHeaders.value = data.headers
    previewRows.value = data.preview_rows
    fieldMappings.value = data.field_mapping
    mappingTemplates.value = (await getTemplates(form.data_type)).data
    Object.assign(previewStats, { total: data.total_rows, valid: 0, errors: 0 })
    validationChecks.value = []
    ElMessage.success(`File saved. Import job #${data.job_id} has been created.`)
    await loadJobs()
  } finally { loading.value = false }
}
async function runValidation(jobId = currentJobId.value) {
  if (!jobId) return ElMessage.warning('Upload a file and create an import job first.')
  loading.value = true
  try {
    if (currentJobId.value === jobId && fieldMappings.value.length) {
      await updateJobMapping(jobId, fieldMappings.value)
    }
    const { data } = await validateJob(jobId)
    validationChecks.value = data.checks
    currentJobStatus.value = data.status
    Object.assign(previewStats, { total: data.total_rows, valid: data.valid_rows, errors: data.error_rows })
    const preview = await getJobPreview(jobId)
    previewHeaders.value = preview.data.headers
    previewRows.value = preview.data.rows
    previewErrorRows.value = preview.data.error_row_numbers
    if (data.status === 'validated') ElMessage.success('Validation passed. The job is ready for submission.')
    else ElMessage.warning('Validation identified issues. Review the error log before continuing.')
    await loadJobs()
  } finally { loading.value = false }
}
async function submit(jobId = currentJobId.value) {
  if (!jobId) return ElMessage.warning('No import job is selected.')
  const { data } = await submitJob(jobId)
  if (currentJobId.value === jobId) currentJobStatus.value = data.status
  ElMessage.success('The job has been submitted for administrator approval.')
  await loadJobs()
}
async function confirm(jobId = currentJobId.value) {
  if (!jobId) return ElMessage.warning('No import job is selected.')
  const job = jobs.value.find(item => item.job_id === jobId) || (await getJobDetail(jobId)).data
  let confirmation: string | undefined
  if (job.update_mode === 'full_replace' || job.update_mode === 'replace_scope') {
    const phrase = job.update_mode === 'full_replace' ? `FULL_REPLACE:${jobId}` : `REPLACE:${jobId}`
    const { value } = await ElMessageBox.prompt(
      `This operation will create a backup, delete the selected scope, and write to the production tables. Enter the confirmation phrase: ${phrase}`,
      job.update_mode === 'full_replace' ? 'Confirm Full Replacement' : 'Confirm Scoped Replacement',
      { type: 'warning', inputPlaceholder: phrase, inputValidator: value => value === phrase || 'The confirmation phrase is incorrect.' }
    )
    confirmation = value
  } else {
    await ElMessageBox.confirm('Validated data will be written to the production tables in a single database transaction and will immediately become available to website queries. Continue?', 'Approve Production Import', { type: 'warning' })
  }
  await confirmJob(jobId, confirmation)
  if (currentJobId.value === jobId) currentJobStatus.value = 'completed'
  ElMessage.success('Production import completed. Website queries now use the new data.')
  await Promise.all([loadJobs(), loadVersions()])
}
async function cancel(jobId = currentJobId.value) {
  if (!jobId) return
  await ElMessageBox.confirm('The uploaded file will be retained for audit purposes after cancellation. Continue?', 'Cancel Import Job', { type: 'warning' })
  await cancelJob(jobId)
  ElMessage.success('The import job has been cancelled.')
  await loadJobs()
}
async function loadJobs() {
  const params: Record<string, unknown> = { page: jobFilters.page, page_size: jobFilters.page_size }
  if (jobFilters.data_type) params.data_type = jobFilters.data_type
  if (jobFilters.status) params.status = jobFilters.status
  const { data } = await getJobs(params)
  jobs.value = data.items
  jobTotal.value = data.total
  if (!selectedErrorJob.value && errorJobs.value.length) selectedErrorJob.value = errorJobs.value[0].job_id
}
async function viewJob(row: ImportJob) {
  const [{ data: detail }, { data: preview }] = await Promise.all([getJobDetail(row.job_id), getJobPreview(row.job_id)])
  currentJobId.value = detail.job_id
  currentJobStatus.value = detail.status
  form.data_type = detail.data_type
  form.update_mode = detail.update_mode
  form.update_scope_type = detail.update_scope_type || 'all'
  form.update_scope_value = detail.update_scope_value || ''
  mappingTemplates.value = (await getTemplates(detail.data_type)).data
  fieldMappings.value = detail.field_mapping || []
  previewHeaders.value = preview.headers
  previewRows.value = preview.rows
  previewErrorRows.value = preview.error_row_numbers
  Object.assign(previewStats, { total: preview.total_rows, valid: preview.valid_rows, errors: preview.error_rows })
  validationChecks.value = []
  activeTab.value = 'import'
}
async function showErrors(row?: ImportJob) {
  const jobId = row?.job_id || selectedErrorJob.value
  if (!jobId) { errors.value = []; return }
  selectedErrorJob.value = jobId
  const { data } = await getJobErrors(jobId)
  errors.value = data
  activeTab.value = 'errors'
}
async function downloadOriginal(row: ImportJob) {
  const { data } = await downloadOriginalFile(row.job_id)
  saveBlob(data, row.filename || `job_${row.job_id}`)
}
async function downloadErrors() {
  if (!selectedErrorJob.value) return
  const { data } = await downloadJobErrors(selectedErrorJob.value)
  saveBlob(data, `job_${selectedErrorJob.value}_errors.csv`)
}
async function loadVersions() {
  const params: Record<string, unknown> = { page: versionFilters.page, page_size: versionFilters.page_size }
  if (versionFilters.data_type) params.data_type = versionFilters.data_type
  const { data } = await getVersions(params)
  versions.value = data.items
  versionTotal.value = data.total
}
async function loadTemplates() {
  const { data } = await getTemplates(templateDataType.value)
  templates.value = data
}
async function downloadFieldTemplate() {
  const { data } = await downloadTemplate(templateDataType.value, templateFormat.value)
  saveBlob(data, `${templateDataType.value}_template.${templateFormat.value}`)
}
async function rollback(row: DataVersion) {
  const phrase = `ROLLBACK:${row.version_id}`
  const { value } = await ElMessageBox.prompt(
    `Only the latest active site-wide version can be rolled back. The system will verify the backup SHA256 checksum and execute a reverse transaction. Enter: ${phrase}`,
    `Rollback ${row.version_no}`,
    { type: 'error', inputPlaceholder: phrase, inputValidator: value => value === phrase || 'The confirmation phrase is incorrect.' }
  )
  await rollbackVersion(row.version_id, value)
  ElMessage.success('Version rollback completed. The previous website data have been restored.')
  await Promise.all([loadVersions(), loadJobs()])
}
async function loadDictionary() {
  const params: Record<string, unknown> = {}
  if (dictionaryFilters.module_name) params.module_name = dictionaryFilters.module_name
  if (dictionaryFilters.table_name) params.table_name = dictionaryFilters.table_name
  if (dictionaryFilters.keyword) params.keyword = dictionaryFilters.keyword
  const { data } = await getDictionary(params)
  dictionary.value = data
}
function previewRowClass({ row }: { row: Record<string, unknown> }) {
  return previewErrorRows.value.includes(Number(row.__row_number)) ? 'error-preview-row' : ''
}
onMounted(async () => {
  loading.value = true
  try {
    await loadDataTypes()
    mappingTemplates.value = (await getTemplates(form.data_type)).data
    await Promise.all([loadJobs(), loadVersions(), loadTemplates(), loadDictionary()])
  } finally { loading.value = false }
})
</script>

<template>
  <div v-loading="loading" class="page data-admin-page">
    <section class="admin-hero">
      <div><p class="section-label">Scientific data stewardship</p><h1>Data Management Center</h1><p>Upload BED, CSV, TSV, or JSON files for field mapping, validation, review, transactional import, release tracking, and immediate website synchronization.</p></div>
      <div class="safety-note"><b>TRANSACTIONAL IMPORT · LIVE</b><span>Production imports use allowlisted fields, single-transaction writes, SHA256-verified backups, and controlled rollback. Approved data become immediately queryable.</span></div>
    </section>

    <section class="card management-shell">
      <el-tabs v-model="activeTab" class="management-tabs">
        <el-tab-pane label="Data Import" name="import">
          <aside v-if="supportsTissueScope" class="tissue-batch-guide">
            <div class="tissue-badge">TISSUE BATCH</div>
            <div><b>Tissue-batched imports supported</b><p>Import the tissue dictionary first, then select “Specified Tissue” and enter a stable tissue_id. Each file must contain one tissue only; every tissue_id is checked row by row before the job can be submitted.</p></div>
          </aside>
          <div class="import-grid">
            <section class="import-config">
              <div class="section-title"><span>01</span><div><h2>Import Configuration</h2><p>Select the data type, update strategy, and controlled scope.</p></div></div>
              <el-form label-position="top">
                <el-form-item label="Data Type">
                  <el-select v-model="form.data_type" filterable style="width:100%" @change="onDataTypeChange"><el-option v-for="item in dataTypes" :key="item.key" :label="`${item.name} · ${item.key}`" :value="item.key"><span>{{item.name}}</span><small class="option-code">{{item.key}}</small></el-option></el-select>
                </el-form-item>
                <div class="type-description"><b>Target table</b><span>{{selectedType?.target_table}}</span><p>{{selectedType?.description}}</p></div>
                <el-form-item label="Update Strategy">
                  <el-radio-group v-model="form.update_mode" class="mode-group">
                    <el-radio value="append"><b>Append</b><small>Add new records only</small></el-radio>
                    <el-radio value="upsert"><b>Upsert</b><small>Update or insert by primary/unique key</small></el-radio>
                    <el-radio value="replace_scope"><b>Replace Scope</b><small>Back up, then replace the selected scope</small></el-radio>
                    <el-radio v-if="isSuperAdmin" value="full_replace"><b>Full Replacement</b><small>Requires super-administrator confirmation</small></el-radio>
                  </el-radio-group>
                </el-form-item>
                <div class="scope-grid"><el-form-item label="Update Scope"><el-select v-model="form.update_scope_type" style="width:100%"><el-option v-for="item in scopeOptions" :key="item" :label="scopeNames[item]||item" :value="item"/></el-select></el-form-item><el-form-item v-if="form.update_scope_type!=='all'" label="Scope Value"><el-input v-model="form.update_scope_value" :placeholder="isTissueBatch?'e.g., TIS001':`Enter a value for ${scopeNames[form.update_scope_type]||'the selected scope'}`"/></el-form-item></div>
                <p v-if="isTissueBatch" class="scope-hint"><b>Tissue-batch protection enabled:</b> The file must contain tissue_id, and every row must exactly match the scope value above. Use “Replace Scope” when replacing a complete dataset for the same tissue.</p>
              </el-form>
            </section>

            <section class="upload-section">
              <div class="section-title"><span>02</span><div><h2>Upload Data File</h2><p>CSV, TSV, BED, JSON, and gzip-compressed BED/CSV/TSV files are supported up to 200 MB.</p></div></div>
              <el-upload v-model:file-list="fileList" drag :auto-upload="false" :limit="1" accept=".csv,.tsv,.bed,.json,.gz" :on-change="handleFileChange" :on-remove="handleFileRemove">
                <el-icon class="upload-icon"><UploadFilled/></el-icon><div class="el-upload__text">Drop a file here, or <em>select a file</em></div><template #tip><div class="el-upload__tip">Files are stored under a UUID and assigned an MD5 checksum. Headerless BED files use the defined BED column order; mappings can be adjusted below.</div></template>
              </el-upload>
              <div v-if="selectedFile" class="file-summary"><Document/><div><b>{{selectedFile.name}}</b><span>{{fileSize(selectedFile.size)}} · {{selectedFile.name.split('.').pop()?.toUpperCase()}}</span></div><i>Ready to upload</i></div>
              <div class="primary-actions"><el-button @click="downloadFieldTemplate"><el-icon><Download/></el-icon>Download Field Template</el-button><el-button type="primary" :disabled="!selectedFile" @click="upload">Upload and Create Job</el-button></div>
            </section>
          </div>

          <section v-if="currentJobId" class="workflow-result">
            <div class="result-head"><div><span class="job-code">IMPORT JOB #{{currentJobId}}</span><h2>Field Mapping and Data Preview</h2></div><div class="workflow-steps"><span class="done">Uploaded</span><i/><span :class="{done:validationChecks.length}">Validated</span><i/><span>Pending approval</span></div></div>
            <div class="mapping-preview-grid">
              <section class="sub-card"><div class="sub-head"><h3>Field Mapping</h3><span>{{fieldMappings.length}} uploaded fields</span></div><el-table :data="fieldMappings" max-height="360" size="small"><el-table-column prop="source_field" label="Source Field" min-width="130"/><el-table-column label="Target Field" min-width="145"><template #default="s"><el-select v-model="s.row.target_field" size="small" clearable><el-option v-for="field in mappingTemplates" :key="field.field_name" :label="field.field_name" :value="field.field_name"/></el-select></template></el-table-column><el-table-column label="Required" width="85"><template #default="s"><span :class="s.row.is_required?'required-dot':'optional-dot'">{{s.row.is_required?'Yes':'No'}}</span></template></el-table-column><el-table-column prop="description" label="Description" min-width="180" show-overflow-tooltip/></el-table></section>
              <section class="sub-card"><div class="sub-head"><h3>Data Overview</h3><div class="mini-stats"><span>Total <b>{{previewStats.total}}</b></span><span>Valid <b>{{previewStats.valid}}</b></span><span>Errors <b class="error-number">{{previewStats.errors}}</b></span></div></div><div class="preview-table-wrap"><el-table :data="previewRows" :row-class-name="previewRowClass" max-height="360" size="small" border><el-table-column type="index" label="#" width="52"/><el-table-column v-for="header in displayedHeaders" :key="header" :prop="header" :label="header" min-width="125" show-overflow-tooltip/></el-table></div><p v-if="previewHeaders.length>10" class="column-note">The first 10 of {{previewHeaders.length}} fields are displayed for readability.</p></section>
            </div>
            <section v-if="validationChecks.length" class="validation-panel"><div class="sub-head"><h3>Validation Results</h3><span>Server-side validation is authoritative</span></div><div class="check-grid"><article v-for="check in validationChecks" :key="check.key" :class="check.status"><i>{{check.status==='passed'?'✓':check.status==='failed'?'!':'·'}}</i><div><b>{{check.label}}</b><span>{{check.message}}</span></div></article></div></section>
            <div class="workflow-actions"><el-button @click="clearCurrentResult">Close Current View</el-button><el-button :disabled="!['uploaded','validation_failed','validated'].includes(currentJobStatus)" @click="runValidation()">Save Mapping and Validate</el-button><el-button :disabled="currentJobStatus!=='validated'||previewStats.errors>0" @click="submit()">Submit for Approval</el-button><el-button v-if="canConfirm&&currentJobStatus==='pending_confirm'" type="primary" @click="confirm()">Approve Production Import</el-button></div>
          </section>
          <el-empty v-else description="Upload a file to view field mappings, the first 20 rows, and validation results."/>
        </el-tab-pane>

        <el-tab-pane label="Import Jobs" name="jobs">
          <div class="tab-toolbar"><el-select v-model="jobFilters.data_type" placeholder="All Data Types" clearable filterable><el-option v-for="item in dataTypes" :key="item.key" :label="item.name" :value="item.key"/></el-select><el-select v-model="jobFilters.status" placeholder="All Statuses" clearable><el-option v-for="(label,value) in statusNames" :key="value" :label="label" :value="value"/></el-select><el-button type="primary" @click="jobFilters.page=1;loadJobs()">Search Jobs</el-button><el-button :icon="Refresh" @click="loadJobs">Refresh</el-button></div>
          <el-table :data="jobs" border><el-table-column prop="job_id" label="Job ID" width="82"/><el-table-column label="Data Type" min-width="160"><template #default="s"><b>{{typeName(s.row.data_type)}}</b><small class="cell-code">{{s.row.data_type}}</small></template></el-table-column><el-table-column prop="update_mode" label="Strategy" width="135"><template #default="s">{{updateModeNames[s.row.update_mode]}}</template></el-table-column><el-table-column label="Update Scope" min-width="145"><template #default="s">{{scopeNames[s.row.update_scope_type]||s.row.update_scope_type}}<small class="cell-code">{{s.row.update_scope_value||'—'}}</small></template></el-table-column><el-table-column prop="filename" label="File" min-width="165" show-overflow-tooltip/><el-table-column label="Rows" width="120"><template #default="s">{{s.row.valid_rows}} / {{s.row.total_rows}}<small class="cell-code error-text" v-if="s.row.error_rows">{{s.row.error_rows}} errors</small></template></el-table-column><el-table-column label="Status" width="135"><template #default="s"><el-tag :type="statusTypes[s.row.status]" effect="plain">{{statusNames[s.row.status]}}</el-tag></template></el-table-column><el-table-column prop="created_by_name" label="Uploaded By" width="115"/><el-table-column label="Created" width="175"><template #default="s">{{fmt(s.row.created_at)}}</template></el-table-column><el-table-column label="Actions" fixed="right" width="390"><template #default="s"><el-button link type="primary" @click="viewJob(s.row)">Details / Preview</el-button><el-button v-if="['uploaded','validation_failed'].includes(s.row.status)" link @click="runValidation(s.row.job_id)">Validate</el-button><el-button v-if="s.row.status==='validated'" link @click="submit(s.row.job_id)">Submit</el-button><el-button v-if="s.row.status==='pending_confirm'&&canConfirm" link type="primary" @click="confirm(s.row.job_id)">Approve</el-button><el-button v-if="s.row.error_rows" link type="danger" @click="showErrors(s.row)">Errors</el-button><el-button link @click="downloadOriginal(s.row)">Original File</el-button><el-button v-if="!['completed','cancelled','importing'].includes(s.row.status)" link @click="cancel(s.row.job_id)">Cancel</el-button></template></el-table-column></el-table>
          <div class="table-footer"><span>{{jobTotal}} jobs</span><el-pagination v-model:current-page="jobFilters.page" v-model:page-size="jobFilters.page_size" background layout="total, sizes, prev, pager, next" :total="jobTotal" :page-sizes="[10,20,50]" @change="loadJobs"/></div>
        </el-tab-pane>

        <el-tab-pane label="Data Releases" name="versions">
          <div class="tab-toolbar"><el-select v-model="versionFilters.data_type" placeholder="All Data Types" clearable filterable><el-option v-for="item in dataTypes" :key="item.key" :label="item.name" :value="item.key"/></el-select><el-button type="primary" @click="versionFilters.page=1;loadVersions()">Search Releases</el-button><span class="toolbar-note">Each release represents a production table change and retains a verifiable pre-import backup.</span></div>
          <el-table :data="versions" border><el-table-column prop="version_id" label="Release ID" width="90"/><el-table-column prop="version_no" label="Release" width="110"><template #default="s"><b class="version-code">{{s.row.version_no}}</b></template></el-table-column><el-table-column label="Data Type" min-width="160"><template #default="s">{{typeName(s.row.data_type)}}</template></el-table-column><el-table-column prop="target_tables" label="Affected Tables" min-width="155"/><el-table-column label="Strategy" width="140"><template #default="s">{{updateModeNames[s.row.update_mode]||s.row.update_mode}}</template></el-table-column><el-table-column prop="inserted_rows" label="Inserted" width="80"/><el-table-column prop="updated_rows" label="Updated" width="80"/><el-table-column prop="deleted_rows" label="Deleted" width="80"/><el-table-column label="Status" width="120"><template #default="s"><el-tag v-if="s.row.state==='rolled_back'" type="info" effect="plain">Rolled Back</el-tag><el-tag v-else-if="s.row.state==='rollback'" type="warning" effect="plain">Rollback Record</el-tag><el-tag v-else-if="s.row.is_current" type="success" effect="plain">Current</el-tag><span v-else>Historical</span></template></el-table-column><el-table-column prop="created_by_name" label="Created By" width="110"/><el-table-column label="Created" width="175"><template #default="s">{{fmt(s.row.created_at)}}</template></el-table-column><el-table-column label="Action" width="100"><template #default="s"><el-button v-if="isSuperAdmin&&s.row.state==='active'" link type="danger" @click="rollback(s.row)">Rollback</el-button><span v-else>—</span></template></el-table-column></el-table>
          <div class="table-footer"><span>{{versionTotal}} releases</span><el-pagination v-model:current-page="versionFilters.page" :page-size="versionFilters.page_size" background layout="total, prev, pager, next" :total="versionTotal" @change="loadVersions"/></div>
        </el-tab-pane>

        <el-tab-pane label="Error Log" name="errors">
          <div class="tab-toolbar"><el-select v-model="selectedErrorJob" placeholder="Select a job with validation errors" filterable @change="showErrors()"><el-option v-for="job in errorJobs" :key="job.job_id" :label="`#${job.job_id} · ${job.filename}`" :value="job.job_id"/></el-select><el-button :disabled="!selectedErrorJob" @click="showErrors()">Load Errors</el-button><el-button :disabled="!selectedErrorJob" :icon="Download" @click="downloadErrors">Download Error Report</el-button><span class="toolbar-note">Validation errors are generated server-side and retained for audit.</span></div>
          <el-table :data="errors" border><el-table-column prop="error_id" label="Error ID" width="85"/><el-table-column prop="job_id" label="Job ID" width="80"/><el-table-column prop="row_number" label="Row" width="72"/><el-table-column prop="field_name" label="Field" width="130"/><el-table-column label="Error Type" width="180"><template #default="s"><el-tag type="danger" effect="plain">{{errorTypeNames[s.row.error_type]||s.row.error_type}}</el-tag></template></el-table-column><el-table-column prop="error_message" label="Error Message" min-width="250"/><el-table-column prop="raw_value" label="Raw Value" min-width="140" show-overflow-tooltip/><el-table-column label="Created" width="175"><template #default="s">{{fmt(s.row.created_at)}}</template></el-table-column></el-table>
          <el-empty v-if="!errors.length" description="Select a failed validation job to inspect its errors."/>
        </el-tab-pane>

        <el-tab-pane label="Field Templates" name="templates">
          <div class="template-layout"><aside><p class="section-label">Template catalogue</p><h2>Field Templates</h2><p>CSV and TSV templates include headers and examples. BED templates follow a fixed column order. Use TSV when a BED template is not available for the selected data type.</p><el-select v-model="templateDataType" filterable style="width:100%" @change="loadTemplates"><el-option v-for="item in dataTypes" :key="item.key" :label="item.name" :value="item.key"/></el-select><el-radio-group v-model="templateFormat"><el-radio-button value="csv">CSV</el-radio-button><el-radio-button value="tsv">TSV</el-radio-button><el-radio-button value="bed">BED</el-radio-button></el-radio-group><el-button type="primary" :icon="Download" @click="downloadFieldTemplate">Download Template</el-button></aside><section><div class="sub-head"><h3>{{typeName(templateDataType)}}</h3><span>Target tables: {{dataTypes.find(x=>x.key===templateDataType)?.target_table}}</span></div><el-table :data="templates" border><el-table-column prop="field_name" label="Field Name" min-width="145"><template #default="s"><b class="field-code">{{s.row.field_name}}</b></template></el-table-column><el-table-column prop="field_name_cn" label="Meaning" min-width="150"/><el-table-column prop="data_type_sql" label="Data Type" width="145"/><el-table-column label="Constraints" width="180"><template #default="s"><el-tag v-if="s.row.is_required" size="small" type="danger" effect="plain">Required</el-tag><el-tag v-if="s.row.is_primary_key" size="small" effect="plain">Primary Key</el-tag><el-tag v-if="s.row.is_foreign_key" size="small" type="warning" effect="plain">Foreign Key</el-tag></template></el-table-column><el-table-column prop="example_value" label="Example" min-width="150"/><el-table-column prop="description" label="Description" min-width="210"/></el-table></section></div>
        </el-tab-pane>

        <el-tab-pane label="Data Dictionary" name="dictionary">
          <div class="tab-toolbar"><el-input v-model="dictionaryFilters.module_name" placeholder="Module" clearable/><el-input v-model="dictionaryFilters.table_name" placeholder="Table" clearable/><el-input v-model="dictionaryFilters.keyword" placeholder="Field name, meaning, or description" clearable @keyup.enter="loadDictionary"/><el-button type="primary" @click="loadDictionary">Search Dictionary</el-button><el-button @click="Object.assign(dictionaryFilters,{module_name:'',table_name:'',keyword:''});loadDictionary()">Reset</el-button></div>
          <el-table :data="dictionary" border><el-table-column prop="module_name" label="Module" min-width="120"/><el-table-column prop="table_name" label="Table" min-width="145"><template #default="s"><b class="field-code">{{s.row.table_name}}</b></template></el-table-column><el-table-column prop="field_name" label="Field" min-width="145"><template #default="s"><b class="field-code">{{s.row.field_name}}</b></template></el-table-column><el-table-column prop="field_name_cn" label="Meaning" min-width="150"/><el-table-column prop="data_type_sql" label="Data Type" width="120"/><el-table-column label="Constraints" width="150"><template #default="s"><span v-if="s.row.is_primary_key">PK </span><span v-if="s.row.is_foreign_key">FK </span><span v-if="s.row.is_required">NOT NULL</span><span v-if="!s.row.is_primary_key&&!s.row.is_foreign_key&&!s.row.is_required">—</span></template></el-table-column><el-table-column prop="example_value" label="Example" min-width="135"/><el-table-column prop="description" label="Description" min-width="220"/></el-table>
        </el-tab-pane>
      </el-tabs>
    </section>
  </div>
</template>

<style scoped>
.data-admin-page{display:grid;gap:20px}.admin-hero{position:relative;display:flex;align-items:end;justify-content:space-between;gap:28px;padding:30px 32px;color:#fff;background:linear-gradient(120deg,#052f23,#0a6843);border-left:5px solid #c8a45a;border-radius:12px;overflow:hidden;box-shadow:0 16px 38px rgba(7,61,44,.14)}.admin-hero:after{content:"";position:absolute;width:260px;height:260px;right:-130px;top:-170px;border:1px solid rgba(255,255,255,.15);border-radius:50%;box-shadow:0 0 0 42px rgba(255,255,255,.025)}.admin-hero>div{position:relative;z-index:1}.admin-hero h1{margin:0 0 9px;font:700 32px "Noto Serif SC","Songti SC",serif}.admin-hero p{max-width:850px;margin:0;color:#bdd2c7;line-height:1.7}.admin-hero .section-label{color:#d8bd77}.safety-note{max-width:390px;padding:14px 16px;display:grid;gap:7px;background:rgba(2,35,25,.38);border:1px solid rgba(255,255,255,.18);border-radius:8px;color:#bed1c7;font-size:11px;line-height:1.5}.safety-note b{color:#f0dfad;font:9px ui-monospace,monospace;letter-spacing:.13em}.management-shell{overflow:hidden}.management-tabs:deep(.el-tabs__header){margin:0;padding:0 22px;background:#f4f8f4;border-bottom:1px solid #d9e5dd}.management-tabs:deep(.el-tabs__nav-wrap:after){display:none}.management-tabs:deep(.el-tabs__item){height:58px;color:#60766b}.management-tabs:deep(.el-tabs__item.is-active){color:#075c3b;font-weight:700}.management-tabs:deep(.el-tabs__active-bar){height:3px;background:#0b6b43}.management-tabs:deep(.el-tab-pane){padding:22px}.tissue-batch-guide{display:flex;align-items:flex-start;gap:14px;margin-bottom:16px;padding:14px 16px;border:1px solid #d8e3d3;border-left:4px solid #c8a45a;border-radius:8px;background:#f8faf3}.tissue-batch-guide .tissue-badge{flex:none;padding:5px 7px;border-radius:4px;background:#0b6b43;color:#fff;font:8px ui-monospace,monospace;letter-spacing:.12em}.tissue-batch-guide b{color:#17372c;font-size:12px}.tissue-batch-guide p{margin:4px 0 0;color:#667c70;font-size:10px;line-height:1.55}.import-grid{display:grid;grid-template-columns:1fr 1.15fr;gap:18px}.import-config,.upload-section,.sub-card,.validation-panel{border:1px solid #dce5df;border-radius:9px;background:#fff}.import-config,.upload-section{padding:21px}.section-title{display:flex;gap:12px;margin-bottom:18px}.section-title>span{display:grid;place-items:center;width:30px;height:30px;border:1px solid #8eb6a0;border-radius:50%;color:#0b6b43;background:#edf6f0;font:9px ui-monospace,monospace}.section-title h2{margin:0 0 4px;color:#17372c;font-size:15px}.section-title p{margin:0;color:#7c8d84;font-size:11px}.type-description{margin:-6px 0 16px;padding:12px 13px;background:#eff6f1;border-left:3px solid #0b6b43;border-radius:0 6px 6px 0;font-size:11px}.type-description b{margin-right:8px;color:#075c3b}.type-description span{font-family:ui-monospace,monospace}.type-description p{margin:6px 0 0;color:#6d8076}.mode-group{display:grid;width:100%;grid-template-columns:1fr 1fr;gap:8px}.mode-group :deep(.el-radio){height:auto;min-height:61px;margin:0;padding:11px;border:1px solid #d9e4dd;border-radius:7px}.mode-group :deep(.el-radio.is-checked){background:#edf6f0;border-color:#71a78a}.mode-group b,.mode-group small{display:block}.mode-group small{margin-top:4px;color:#87978f;font-size:10px}.scope-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}.scope-hint{margin:-4px 0 12px;padding:10px 12px;border-radius:6px;background:#fff8e6;color:#6b592d;font-size:10px;line-height:1.55}.scope-hint b{color:#4d3c16}.option-code{float:right;margin-left:20px;color:#929f98}.upload-section:deep(.el-upload-dragger){padding:40px 15px;background:#f7faf7;border-color:#b9d1c3;border-radius:9px}.upload-section:deep(.el-upload-dragger:hover){background:#f0f7f2;border-color:#0b6b43}.upload-icon{font-size:42px;color:#3c8463}.file-summary{display:flex;align-items:center;gap:12px;margin-top:15px;padding:13px;border:1px solid #d6e4db;border-radius:7px;background:#f4f8f5}.file-summary>svg{width:22px;color:#0b6b43}.file-summary div{display:grid;gap:3px;flex:1}.file-summary span{color:#798b81;font-size:10px}.file-summary i{color:#56806b;font-size:10px;font-style:normal}.primary-actions{display:flex;justify-content:flex-end;gap:8px;margin-top:15px}.workflow-result{margin-top:22px;padding-top:22px;border-top:1px solid #d9e5dd}.result-head{display:flex;align-items:center;justify-content:space-between;margin-bottom:15px}.result-head h2{margin:4px 0 0;font-size:17px}.job-code{color:#0b6b43;font:9px ui-monospace,monospace;letter-spacing:.1em}.workflow-steps{display:flex;align-items:center;color:#96a29c;font-size:10px}.workflow-steps i{width:34px;height:1px;margin:0 7px;background:#cddbd2}.workflow-steps span.done{color:#075c3b;font-weight:700}.mapping-preview-grid{display:grid;grid-template-columns:.85fr 1.3fr;gap:15px}.sub-card{min-width:0;overflow:hidden}.sub-head{min-height:50px;padding:11px 15px;display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #e1e8e3;background:#fbfcfa}.sub-head h3{margin:0;font-size:13px}.sub-head>span{color:#808f87;font-size:10px}.mini-stats{display:flex;gap:12px;color:#7d8c84;font-size:10px}.mini-stats b{color:#244438}.error-number,.error-text{color:#a23d3d!important}.required-dot{color:#9a3535}.optional-dot{color:#808f88}.preview-table-wrap{overflow:auto}.column-note{margin:9px 12px;color:#85938c;font-size:10px}.validation-panel{margin-top:15px;overflow:hidden}.check-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:0}.check-grid article{min-height:72px;padding:13px;display:flex;gap:10px;border-right:1px solid #e4ebe6;border-bottom:1px solid #e4ebe6}.check-grid i{display:grid;place-items:center;flex:0 0 22px;height:22px;border-radius:50%;font-style:normal}.check-grid b,.check-grid span{display:block}.check-grid b{font-size:11px}.check-grid span{margin-top:5px;color:#7f8e86;font-size:10px;line-height:1.4}.check-grid .passed i{color:#0b6b43;background:#e4f2e9}.check-grid .failed i{color:#8b2d2d;background:#f3e1e1}.check-grid .warning i{color:#725d25;background:#f2ecd8}.workflow-actions{display:flex;justify-content:flex-end;gap:8px;margin-top:15px}.tab-toolbar{display:flex;gap:9px;align-items:center;margin-bottom:15px;padding:13px;background:#f4f8f5;border:1px solid #dce6df;border-radius:8px}.tab-toolbar>.el-select,.tab-toolbar>.el-input{width:220px}.toolbar-note{margin-left:auto;color:#7e8d85;font-size:10px}.cell-code{display:block;margin-top:4px;color:#89968f;font:9px ui-monospace,monospace}.version-code,.field-code{font-family:ui-monospace,monospace;color:#0a5b3b}.template-layout{display:grid;grid-template-columns:250px minmax(0,1fr);gap:18px}.template-layout aside{padding:20px;background:linear-gradient(145deg,#edf5ef,#f8faf7);border:1px solid #d5e2d9;border-radius:9px}.template-layout aside h2{margin:0 0 9px;color:#17372c;font-size:18px}.template-layout aside p:not(.section-label){color:#6e8177;font-size:11px;line-height:1.7}.template-layout aside .el-select,.template-layout aside .el-radio-group,.template-layout aside .el-button{width:100%;margin-top:13px}.template-layout aside .el-radio-group:deep(.el-radio-button){width:33.333%}.template-layout aside .el-radio-group:deep(.el-radio-button__inner){width:100%}.template-layout section{min-width:0;overflow:hidden;border:1px solid #d9e4dd;border-radius:9px}.data-admin-page :deep(.error-preview-row td.el-table__cell){background:#fff0f0!important}.data-admin-page :deep(.el-tag+.el-tag){margin-left:4px}@media(max-width:1050px){.admin-hero{align-items:flex-start;flex-direction:column}.import-grid,.mapping-preview-grid,.template-layout{grid-template-columns:1fr}.check-grid{grid-template-columns:repeat(2,1fr)}.tab-toolbar{align-items:stretch;flex-wrap:wrap}.toolbar-note{width:100%;margin:3px 0 0}}
</style>
