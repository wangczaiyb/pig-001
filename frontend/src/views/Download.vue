<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Download as DownloadIcon, Document } from '@element-plus/icons-vue'
import { useRouter } from 'vue-router'
import { downloadDataset, getDownloads } from '../api/download'
import type { DownloadItem } from '../types'

const router = useRouter()
const active = ref('All Data')
const items = ref<DownloadItem[]>([])
const loading = ref(false)
const categories = computed(() => ['All Data', ...Array.from(new Set(items.value.map(item => item.category)))])
const filtered = computed(() => active.value === 'All Data' ? items.value : items.value.filter(x => x.category === active.value))
const currentRelease = computed(() => {
  const values = items.value.map(item => item.updated_at).filter(value => value !== 'Not yet released').sort()
  return values.length ? values[values.length - 1].slice(0, 10) : 'Not yet released'
})
async function load() {
  loading.value = true
  try { items.value = (await getDownloads()).data.items || [] }
  finally { loading.value = false }
}
async function download(item: DownloadItem) {
  const { data } = await downloadDataset(item.key)
  const url = URL.createObjectURL(data)
  const link = document.createElement('a')
  link.href = url
  link.download = `${item.key}.${item.format.toLowerCase()}`
  link.click()
  URL.revokeObjectURL(url)
  ElMessage.success(`The current database version of “${item.name}” has been exported.`)
}
onMounted(load)
</script>

<template>
  <div v-loading="loading" class="page">
    <section class="download-hero">
      <div>
        <p class="section-label">NEAU data portal</p>
        <h1>Data Downloads</h1>
        <p>Export standardized BED, TSV, CSV, and JSON files from the current MySQL data release.</p>
      </div>
      <div class="release">
        <span>Current release</span>
        <strong><i/>PERDB LIVE</strong>
        <small>Sscrofa11.1 · {{ currentRelease }}</small>
      </div>
    </section>

    <div class="download-layout">
      <aside class="card categories">
        <div class="card-header"><h2>Data Categories</h2></div>
        <button v-for="(c,i) in categories" :key="c" :class="{ active: c === active }" @click="active = c">
          <span>0{{ i + 1 }}</span>{{ c }}<b>{{ c === 'All Data' ? items.length : items.filter(x => x.category === c).length }}</b>
        </button>
        <div class="license"><strong>Use and Citation</strong><p>Exports reflect the current database release. Before publication, include the applicable data license, release identifier, and citation required by the research group.</p></div>
      </aside>

      <main class="content-stack">
        <section class="summary-row">
          <article class="card"><small>DATASETS</small><strong>{{ filtered.length }}</strong><span>Available datasets</span></article>
          <article class="card"><small>FORMATS</small><strong>{{ new Set(items.map(x => x.format)).size }}</strong><span>File formats</span></article>
          <article class="card"><small>RECORDS</small><strong>{{ items.reduce((sum,x) => sum + x.record_count,0).toLocaleString() }}</strong><span>Current records</span></article>
        </section>
        <section class="card files">
          <div class="card-header">
            <div><h2>{{ active }}</h2><span class="meta-row">{{ filtered.length }} live export datasets</span></div>
            <el-button :icon="Document" @click="router.push('/help')">Format Documentation</el-button>
          </div>
          <article v-for="item in filtered" :key="item.key" class="file-row">
            <div class="file-icon"><small>FILE</small>{{ item.format }}</div>
            <div class="file-main">
              <div><h3>{{ item.name }}</h3><span class="tag">{{ item.category }}</span></div>
              <p>{{ item.description }}</p>
              <div class="file-meta"><span>Format <b>{{ item.format }}</b></span><span>Updated {{ item.updated_at }}</span><span>Records {{ item.size }}</span><span><i/>Generated on demand</span></div>
            </div>
            <el-button type="primary" plain :icon="DownloadIcon" @click="download(item)">Export Data</el-button>
          </article>
          <div v-if="!filtered.length" class="empty-note">No downloadable dataset has been released in this category.</div>
        </section>
      </main>
    </div>
  </div>
</template>

<style scoped>
.download-hero{position:relative;padding:32px 35px;margin-bottom:22px;display:flex;justify-content:space-between;align-items:center;color:#fff;background:linear-gradient(120deg,#052f23,#0a6843);border-left:5px solid #c8a45a;border-radius:12px;overflow:hidden;box-shadow:0 16px 38px rgba(7,61,44,.13)}
.download-hero:after{content:"";position:absolute;width:240px;height:240px;right:-110px;top:-165px;border:1px solid rgba(255,255,255,.14);border-radius:50%;box-shadow:0 0 0 38px rgba(255,255,255,.025)}
.download-hero>div{position:relative;z-index:1}.download-hero h1{margin:4px 0 9px;font:700 33px "Noto Serif SC","Songti SC",serif}.download-hero p{margin:0;color:#bad0c4}.download-hero .section-label{color:#d7b968}
.release{min-width:230px;padding-left:26px;border-left:1px solid rgba(255,255,255,.2)}.release span,.release strong,.release small{display:block}.release span{color:#8fb29f;font:8px ui-monospace,monospace;text-transform:uppercase;letter-spacing:.13em}.release strong{margin:9px 0;color:#f2ead5;font:700 16px ui-monospace,monospace}.release strong i{display:inline-block;width:6px;height:6px;margin-right:7px;border-radius:50%;background:#65c08f;box-shadow:0 0 0 4px rgba(101,192,143,.12)}.release small{color:#91ad9e;font-size:10px}
.download-layout{display:grid;grid-template-columns:260px 1fr;gap:20px}.categories{overflow:hidden;align-self:start}.categories button{width:100%;height:52px;padding:0 16px;display:flex;gap:11px;align-items:center;color:#50675c;background:#fff;border:0;border-bottom:1px solid #e3ebe6;cursor:pointer;text-align:left}.categories button:hover,.categories button.active{color:#075c3b;background:#edf6f0}.categories button.active{border-left:3px solid #0b6b43;font-weight:700}.categories button span{color:#af9455;font:8px ui-monospace,monospace}.categories button b{margin-left:auto;padding:3px 7px;color:#5f756a;background:#edf2ee;border-radius:9px;font-size:9px}.license{padding:19px;color:#6c7f75;background:linear-gradient(145deg,#f4f8f5,#fafbf8)}.license strong{color:#23483a;font-size:12px}.license p{font-size:10px;line-height:1.75}
.summary-row{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}.summary-row article{min-height:86px;padding:16px 19px;display:grid;grid-template-columns:auto 1fr;grid-template-rows:auto auto;align-items:end;column-gap:10px;border-top:3px solid #0b6b43}.summary-row small{grid-column:1/-1;color:#9aab9f;font:8px ui-monospace,monospace;letter-spacing:.12em}.summary-row strong{color:#173d2f;font:700 25px Georgia,serif}.summary-row span{align-self:center;color:#74867c;font-size:10px}
.files{overflow:hidden}.file-row{min-height:128px;padding:20px;display:flex;align-items:center;gap:18px;border-bottom:1px solid #e3ebe5;transition:background .16s}.file-row:hover{background:#fbfdfb}.file-row:last-child{border:0}.file-icon{width:56px;height:62px;display:grid;place-items:center;background:linear-gradient(145deg,#075236,#0b6b43);color:#fff;font:700 10px ui-monospace,monospace;clip-path:polygon(0 0,75% 0,100% 22%,100% 100%,0 100%)}.file-icon small{margin-bottom:-13px;color:#8fc4a7;font-size:6px;letter-spacing:.12em}.file-main{flex:1}.file-main>div{display:flex;align-items:center;gap:10px}.file-main h3{margin:0;color:#1c4133;font-size:15px}.file-main p{margin:9px 0;color:#687b71;line-height:1.55}.file-meta{display:flex!important;gap:18px!important;color:#899890;font-size:9px}.file-meta b{color:#466156}.file-meta i{display:inline-block;width:5px;height:5px;margin-right:5px;border-radius:50%;background:#3ca46f}
@media(max-width:900px){.download-layout{grid-template-columns:1fr}.release{display:none}}
@media(max-width:600px){.download-hero{padding:25px 22px}.summary-row{grid-template-columns:1fr}.file-row{align-items:flex-start;flex-wrap:wrap}.file-main{min-width:calc(100% - 76px)}.file-meta{flex-wrap:wrap}.file-row>.el-button{margin-left:74px}}
</style>
