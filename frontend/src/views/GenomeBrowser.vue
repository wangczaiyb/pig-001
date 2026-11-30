<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import GenomeTrackPanel from '../components/genome/GenomeTrackPanel.vue'
import IgvBrowser from '../components/genome/IgvBrowser.vue'
import { resolveGenomeLocus } from '../api/genome'
import { mockGenomeTracks, mockLocusMap } from '../mock/genome'
import type { IgvTrackConfig, TrackClickPayload } from '../types/genome'

const route = useRoute()
const router = useRouter()
const browserRef = ref<InstanceType<typeof IgvBrowser> | null>(null)
const chromosome = ref('chr1')
const start = ref(100000)
const end = ref(120000)
const keyword = ref('')
const currentLocus = ref(String(route.query.locus || 'chr1:100000-120000'))
const selectedTrackKeys = ref(mockGenomeTracks.filter(track => track.enabled).map(track => track.key))
const selectedFeature = ref('No track feature selected')
const browserReady = ref(false)
const initialTrackKeys = [...selectedTrackKeys.value]
const examples = ['chr1:100000-120000', 'chr2:200000-230000', 'chr5:500000-540000']

const currentChromosome = computed(() => currentLocus.value.split(':')[0] || chromosome.value)
const visibleTracks = computed(() => mockGenomeTracks.filter(track => selectedTrackKeys.value.includes(track.key)))
const sourceLabel = computed(() => String(route.query.enhancer_id || route.query.gene_id || 'Independent session'))

function parseLocus(locus: string) {
  const match = locus.replace(/,/g, '').match(/^(chr[\w.-]+):(\d+)-(\d+)$/i)
  if (!match) return false
  chromosome.value = match[1]
  start.value = Number(match[2])
  end.value = Number(match[3])
  return start.value < end.value
}

async function navigateTo(locus: string, updateUrl = true) {
  if (!parseLocus(locus)) {
    ElMessage.warning('Enter a valid locus, for example chr1:100000-120000.')
    return
  }
  currentLocus.value = `${chromosome.value}:${start.value}-${end.value}`
  await browserRef.value?.searchLocus(currentLocus.value)
  if (updateUrl) {
    await router.replace({ query: { ...route.query, locus: currentLocus.value } })
  }
}

async function jump() {
  const query = keyword.value.trim()
  if (!query) {
    await navigateTo(`${chromosome.value}:${start.value}-${end.value}`)
    return
  }
  if (/^chr[\w.-]+:[\d,]+-[\d,]+$/i.test(query)) {
    await navigateTo(query)
    return
  }
  try {
    const { data } = await resolveGenomeLocus(query)
    await navigateTo(data.locus)
    ElMessage.success(`Navigated to ${query}.`)
  } catch {
    const fallback = mockLocusMap[query.toUpperCase()]
    if (fallback) await navigateTo(fallback)
    else ElMessage.warning('The keyword was not found in the demonstration data. Try GeneA, IGF2, or EnhancerA.')
  }
}

async function toggleTracks(nextKeys: string[]) {
  const previous = new Set(selectedTrackKeys.value)
  const next = new Set(nextKeys)
  selectedTrackKeys.value = [...nextKeys]
  for (const track of mockGenomeTracks) {
    if (next.has(track.key) && !previous.has(track.key)) await browserRef.value?.loadTrack(track)
    if (!next.has(track.key) && previous.has(track.key)) browserRef.value?.removeTrack(track.name)
  }
}

async function reset() {
  await toggleTracks(initialTrackKeys)
  keyword.value = ''
  await navigateTo('chr1:100000-120000')
}

function handleLocusChange(locus: string) {
  if (locus) currentLocus.value = locus.replace(/,/g, '')
}

function handleTrackClick(payload: TrackClickPayload) {
  const values = payload.popupData?.filter(item => item.value != null).slice(0, 5)
    .map(item => `${item.name}: ${String(item.value)}`)
  selectedFeature.value = values?.length ? values.join(' · ') : `${payload.track?.name || 'Track'} feature`
}

function externalPlaceholder(name: string) {
  ElMessage.info(`The ${name} external link will be enabled when the production porcine reference coordinates are integrated.`)
}

watch(() => route.query.locus, locus => {
  if (locus && String(locus) !== currentLocus.value) navigateTo(String(locus), false)
})

onMounted(() => parseLocus(currentLocus.value))
</script>

<template>
  <div class="page genome-page">
    <section class="intro-card">
      <div>
        <p class="section-label">Embedded genomic workspace</p>
        <h1>Genome Browser</h1>
        <p>Explore enhancers, genes, transcripts, and multi-omics annotations in their genomic context.</p>
      </div>
      <div class="demo-note"><b>DEMONSTRATION REFERENCE</b><span>This release uses hg38 to demonstrate IGV.js interactions. It will be replaced by the Sus_scrofa_11.1 porcine reference assembly.</span></div>
    </section>

    <section class="card query-card">
      <div class="query-grid">
        <label><span>Chromosome</span><el-select v-model="chromosome"><el-option v-for="chr in ['chr1','chr2','chr3','chr4','chr5','chrX']" :key="chr" :label="chr" :value="chr" /></el-select></label>
        <label><span>Start</span><el-input-number v-model="start" :min="1" :controls="false" /></label>
        <label><span>End</span><el-input-number v-model="end" :min="2" :controls="false" /></label>
        <label class="keyword"><span>Keyword / Gene / Locus</span><el-input v-model="keyword" placeholder="GeneA, IGF2, or chr1:100000-120000" @keyup.enter="jump" /></label>
        <el-button type="primary" :disabled="!browserReady" @click="jump">Go to Locus</el-button>
      </div>
      <div class="example-row"><span>Example loci</span><button v-for="item in examples" :key="item" type="button" @click="navigateTo(item)">{{ item }}</button></div>
    </section>

    <div class="browser-layout">
      <GenomeTrackPanel :model-value="selectedTrackKeys" :tracks="mockGenomeTracks" @toggle="toggleTracks" @reset="reset" />
      <section class="card browser-card">
        <div class="card-header browser-title">
          <div><p class="section-label">Interactive genome viewer</p><h2>IGV.js · {{ currentLocus }}</h2></div>
          <div class="browser-status"><i :class="{ ready: browserReady }" />{{ browserReady ? 'Browser ready' : 'Initializing browser' }}</div>
        </div>
        <div class="reference-strip"><span>Demo reference: Human GRCh38</span><b>Target reference: Sus_scrofa_11.1</b><span>Source: {{ sourceLabel }}</span></div>
        <IgvBrowser
          ref="browserRef"
          genome="susScr11"
          :locus="currentLocus"
          :tracks="visibleTracks"
          :height="560"
          @browser-ready="browserReady = true"
          @locus-change="handleLocusChange"
          @track-click="handleTrackClick"
        />
      </section>
    </div>

    <section class="info-grid">
      <article class="card"><small>Current Locus</small><strong>{{ currentLocus }}</strong><span>Pan and zoom directly in IGV</span></article>
      <article class="card"><small>Current Chromosome</small><strong>{{ currentChromosome }}</strong><span>Coordinates are displayed as 1-based</span></article>
      <article class="card"><small>Visible Tracks</small><strong>{{ selectedTrackKeys.length }}</strong><span>{{ mockGenomeTracks.length }} demonstration tracks available</span></article>
      <article class="card feature-card"><small>Selected Feature</small><strong>{{ selectedFeature }}</strong><span>Select a track annotation to inspect its details</span></article>
    </section>

    <section class="card external-row">
      <div><p class="section-label">External resources</p><h2>External Genome Resources</h2></div>
      <div><button v-for="name in ['Ensembl','NCBI','UCSC','IGV Web']" :key="name" type="button" @click="externalPlaceholder(name)">{{ name }} <span>↗</span></button></div>
    </section>
  </div>
</template>

<style scoped>
.genome-page { display: grid; gap: 18px; }
.intro-card { position:relative;display:flex;align-items:end;justify-content:space-between;gap:30px;padding:30px 32px;color:#fff;background:linear-gradient(120deg,#052f23,#0a6843);border-left:5px solid #c8a45a;border-radius:12px;overflow:hidden;box-shadow:0 16px 38px rgba(7,61,44,.13); }
.intro-card h1 { margin: 0 0 9px; font: 600 31px Georgia, "Noto Serif SC", serif; }
.intro-card p { margin: 0; color: #bdd1c6; }
.intro-card .section-label { color: #d7b968; }
.demo-note { max-width: 440px; padding: 14px 17px; display: grid; gap: 6px; color: #bdd1c6; background: rgba(2,35,25,.35); border: 1px solid rgba(255,255,255,.18); border-radius:8px;font-size: 11px; line-height: 1.5; }
.demo-note b { color: #f0dfad; font: 9px ui-monospace, monospace; letter-spacing: .13em; }
.query-card { padding: 16px 18px; box-shadow: none; }
.query-grid { display: grid; grid-template-columns: 140px 150px 150px minmax(260px, 1fr) 110px; gap: 11px; align-items: end; }
.query-grid label { display: grid; gap: 7px; color: #545d60; font-size: 11px; }
.query-grid :deep(.el-input-number) { width: 100%; }
.example-row { display: flex; align-items: center; gap: 8px; margin-top: 13px; padding-top: 12px; border-top: 1px solid #e7e9ea; }
.example-row span { margin-right: 3px; color: #737b7e; font-size: 10px; }
.example-row button { padding: 5px 9px; color: #475154; background: #f7f7f7; border: 1px solid #d7dadb; font: 10px ui-monospace, monospace; cursor: pointer; }
.example-row button:hover { color: #075c3b; border-color: #71a78a; background:#edf6f0; }
.browser-layout { display: grid; grid-template-columns: 245px minmax(0, 1fr); gap: 18px; align-items: start; }
.browser-card { min-width: 0; overflow: hidden; box-shadow: none; }
.browser-title { min-height: 62px; }
.browser-title .section-label { margin-bottom: 5px; font-size: 9px; }
.browser-status { color: #737b7d; font-size: 10px; }
.browser-status i { display: inline-block; width: 7px; height: 7px; margin-right: 7px; border-radius: 50%; background: #999; }
.browser-status i.ready { background: #0b6b43; box-shadow: 0 0 0 3px #e5f2e9; }
.reference-strip { min-height: 35px; padding: 0 17px; display: flex; align-items: center; gap: 18px; color: #747d80; background: #f6f7f7; border-bottom: 1px solid #d9ddde; font: 10px ui-monospace, monospace; }
.reference-strip b { color: #374446; }
.reference-strip span:last-child { margin-left: auto; }
.info-grid { display: grid; grid-template-columns: 1.1fr .7fr .7fr 1.8fr; gap: 14px; }
.info-grid article { min-height: 105px; padding: 17px; display: grid; align-content: start; gap: 7px; box-shadow: none; }
.info-grid small { color: #778083; font-size: 10px; }
.info-grid strong { overflow: hidden; color: #1d2426; font: 600 15px ui-monospace, monospace; text-overflow: ellipsis; white-space: nowrap; }
.info-grid span { color: #858d90; font-size: 10px; }
.feature-card strong { font-size: 12px; }
.external-row { padding: 18px; display: flex; justify-content: space-between; align-items: center; box-shadow: none; }
.external-row .section-label { margin-bottom: 4px; font-size: 9px; }
.external-row h2 { margin: 0; font-size: 15px; }
.external-row>div:last-child { display: flex; gap: 8px; }
.external-row button { min-width: 105px; padding: 9px 12px; text-align: left; color: #333; background: #fff; border: 1px solid #d3d7d8; cursor: pointer; }
.external-row button span { float: right; color: #8b9294; }
@media(max-width: 1050px) { .query-grid { grid-template-columns: repeat(3, 1fr); }.keyword { grid-column: span 2; }.browser-layout { grid-template-columns: 1fr; }.info-grid { grid-template-columns: repeat(2, 1fr); } }
</style>
