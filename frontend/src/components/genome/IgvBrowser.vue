<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import igv from 'igv'
import type { IgvTrackConfig, TrackClickPayload } from '../../types/genome'

const props = withDefaults(defineProps<{
  genome?: string
  locus?: string
  tracks?: IgvTrackConfig[]
  height?: number | string
  showControls?: boolean
}>(), {
  genome: 'susScr11',
  locus: 'chr1:100000-120000',
  tracks: () => [],
  height: 520,
  showControls: true
})

const emit = defineEmits<{
  (event: 'locus-change', locus: string): void
  (event: 'track-click', payload: TrackClickPayload): void
  (event: 'browser-ready', browser: unknown): void
}>()

const container = ref<HTMLElement | null>(null)
const browser = ref<any>(null)
const loading = ref(true)
const errorMessage = ref('')
const initialLocus = ref(props.locus)
const browserHeight = computed(() => typeof props.height === 'number' ? `${props.height}px` : props.height)

function cleanTrack(track: IgvTrackConfig) {
  const { key: _key, description: _description, enabled: _enabled, ...config } = track
  return config
}

function referenceFrameToLocus(referenceFrames: any): string {
  const frame = Array.isArray(referenceFrames) ? referenceFrames[0] : referenceFrames
  if (!frame) return getCurrentLocus()
  if (typeof frame.getLocusString === 'function') return frame.getLocusString()
  if (frame.chr && Number.isFinite(frame.start) && Number.isFinite(frame.end)) {
    return `${frame.chr}:${Math.round(frame.start + 1)}-${Math.round(frame.end)}`
  }
  return getCurrentLocus()
}

async function createIgvBrowser() {
  if (!container.value) return
  loading.value = true
  errorMessage.value = ''
  try {
    // susScr11 尚未配置本地 FASTA，第一版使用 IGV 内置 hg38 参考序列演示交互。
    const demoGenome = props.genome === 'susScr11' ? 'hg38' : props.genome
    browser.value = await igv.createBrowser(container.value, {
      genome: demoGenome,
      locus: props.locus,
      tracks: props.tracks.map(cleanTrack),
      showNavigation: props.showControls,
      showChromosomeWidget: props.showControls,
      showIdeogram: props.showControls,
      showRuler: true,
      showCenterGuide: true,
      showCursorTrackGuide: true
    })
    browser.value.on('locuschange', (frames: unknown) => {
      emit('locus-change', referenceFrameToLocus(frames))
    })
    browser.value.on('trackclick', (...args: any[]) => {
      const popupData = args.find(Array.isArray) || []
      const track = args.find(arg => arg && !Array.isArray(arg) && (arg.name || arg.id))
      emit('track-click', { track, popupData })
    })
    emit('browser-ready', browser.value)
  } catch (error) {
    console.error('IGV browser initialization failed', error)
    errorMessage.value = 'The genome browser could not be loaded. Check your network connection and try again.'
  } finally {
    loading.value = false
  }
}

async function searchLocus(locus: string) {
  if (!browser.value || !locus) return false
  return browser.value.search(locus)
}

async function loadTrack(track: IgvTrackConfig) {
  if (!browser.value) return null
  if (browser.value.findTracks?.('name', track.name)?.length) return null
  return browser.value.loadTrack(cleanTrack(track))
}

function removeTrack(trackName: string) {
  if (!browser.value) return
  if (typeof browser.value.removeTrackByName === 'function') {
    browser.value.removeTrackByName(trackName)
    return
  }
  for (const track of browser.value.findTracks?.('name', trackName) || []) browser.value.removeTrack(track)
}

async function resetBrowser() {
  if (!browser.value) return
  const configuredNames = new Set(props.tracks.map(track => track.name))
  for (const track of browser.value.findTracks?.(() => true) || []) {
    if (track.name && configuredNames.has(track.name)) browser.value.removeTrack(track)
  }
  for (const track of props.tracks) await loadTrack(track)
  await searchLocus(initialLocus.value)
}

function getCurrentLocus(): string {
  if (!browser.value?.currentLoci) return props.locus
  const loci = browser.value.currentLoci()
  return Array.isArray(loci) ? loci[0] || props.locus : loci || props.locus
}

watch(() => props.locus, async locus => {
  if (!locus || locus === getCurrentLocus()) return
  await nextTick()
  await searchLocus(locus)
})

onMounted(createIgvBrowser)
onBeforeUnmount(() => {
  if (browser.value) {
    browser.value.off?.('locuschange')
    browser.value.off?.('trackclick')
    igv.removeBrowser(browser.value)
    browser.value = null
  }
})

defineExpose({ searchLocus, loadTrack, removeTrack, resetBrowser, getCurrentLocus })
</script>

<template>
  <div class="igv-shell" :style="{ minHeight: browserHeight }">
    <div ref="container" class="igv-host" />
    <div v-if="loading" class="igv-state">Loading the IGV.js genome browser…</div>
    <div v-else-if="errorMessage" class="igv-state error">
      <strong>Unable to display the IGV browser</strong>
      <span>{{ errorMessage }}</span>
      <el-button size="small" @click="createIgvBrowser">Reload</el-button>
    </div>
  </div>
</template>

<style scoped>
.igv-shell { position: relative; width: 100%; overflow: auto; background: #fff; }
.igv-host { width: 100%; min-width: 720px; }
.igv-state { position: absolute; inset: 0; z-index: 2; display: grid; place-content: center; gap: 10px; text-align: center; color: #666; background: #fafafa; }
.igv-state strong { color: #222; }
.igv-state.error { color: #7b3a3a; }
</style>
