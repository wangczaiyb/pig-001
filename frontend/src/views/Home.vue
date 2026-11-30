<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import { DataAnalysis, Download, Grid, Link, Search } from '@element-plus/icons-vue'
import StatCard from '../components/StatCard.vue'
import SearchBar from '../components/SearchBar.vue'
import { announcements, statisticsMock } from '../mock/statistics'
import { getStatistics } from '../api/enhancer'
import pigTissueAtlas from '../assets/pig-tissue-atlas.jpg'

const router = useRouter()
const keyword = ref('')
const chartEl = ref<HTMLElement | null>(null)
const statistics = ref(statisticsMock)
let chart: echarts.ECharts | null = null

const quickLinks = [
  { n: '01', label: 'Enhancer Search', note: 'Browse by locus, tissue, and evidence', to: '/enhancers', icon: Search },
  { n: '02', label: 'Genes & Transcripts', note: 'Locate associated genes and transcripts', to: '/genes', icon: DataAnalysis },
  { n: '03', label: 'Multi-omics Annotations', note: 'SNP · CpG · TFBS · eQTL', to: '/multiomics', icon: Grid },
  { n: '04', label: 'Regulatory Networks', note: 'Explore enhancer–gene relationships', to: '/network', icon: Link },
  { n: '05', label: 'Data Downloads', note: 'Export the current database release', to: '/downloads', icon: Download }
]

function search() {
  router.push({ path: '/enhancers', query: { keyword: keyword.value } })
}
function useExample(value: string) {
  keyword.value = value
  search()
}
function resize() { chart?.resize() }

onMounted(async () => {
  getStatistics().then(({ data }) => {
    statistics.value = [
      { label: 'Enhancer Records', value: Number(data.enhancers).toLocaleString(), note: 'Candidate regulatory elements' },
      { label: 'Tissue Types', value: String(data.tissues), note: 'Major porcine tissues' },
      { label: 'Regulatory Links', value: Number(data.network_relations).toLocaleString(), note: 'Enhancer–target gene associations' },
      { label: 'Expression Samples', value: Number(data.expression_samples).toLocaleString(), note: 'Normalized expression matrices' }
    ]
  }).catch(() => {})
  await nextTick()
  if (!chartEl.value) return
  chart = echarts.init(chartEl.value)
  chart.setOption({
    grid: { left: 44, right: 18, top: 24, bottom: 34 },
    tooltip: { trigger: 'axis', backgroundColor: '#073d2c', borderWidth: 0, textStyle: { color: '#fff' } },
    xAxis: {
      type: 'category',
      data: ['Skeletal muscle', 'Liver', 'Adipose', 'Heart', 'Brain', 'Lung', 'Kidney'],
      axisLine: { lineStyle: { color: '#cbd8d0' } },
      axisTick: { show: false },
      axisLabel: { color: '#667970' }
    },
    yAxis: {
      type: 'value',
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: '#788a81' },
      splitLine: { lineStyle: { color: '#e7eee9' } }
    },
    series: [{
      type: 'bar',
      data: [42, 36, 39, 28, 31, 24, 26],
      barWidth: 22,
      itemStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: '#0b6b43' },
          { offset: 1, color: '#77a98e' }
        ]),
        borderRadius: [5, 5, 0, 0]
      }
    }]
  })
  window.addEventListener('resize', resize)
})
onBeforeUnmount(() => {
  window.removeEventListener('resize', resize)
  chart?.dispose()
})
</script>

<template>
  <div>
    <section class="hero">
      <div class="hero-orbit one" />
      <div class="hero-orbit two" />
      <div class="hero-grid">
        <div class="hero-copy">
          <div class="university-chip"><i />Northeast Agricultural University <span>NEAU RESEARCH DATA</span></div>
          <p class="eyebrow">PIG ENHANCER REGULATORY DATABASE · PERDB</p>
          <h1>Pig Enhancer<br/><em>Regulatory Database</em></h1>
          <p class="lead">An integrated, searchable atlas connecting porcine enhancers, tissue specificity, eRNA expression, multi-omics evidence, transcription factors, and target genes.</p>
          <SearchBar
            v-model="keyword"
            placeholder="Enhancer ID, gene symbol, or genomic locus, e.g., PERE000001 / IGF2 / chr2:1,484,000-1,528,000"
            button-text="Search Database"
            @search="search"
          />
          <div class="search-hints">
            <span>Example queries</span>
            <button @click="useExample('PERE000001')">PERE000001</button>
            <button @click="useExample('IGF2')">IGF2</button>
            <button @click="useExample('Skeletal muscle')">Skeletal muscle</button>
          </div>
        </div>

        <aside class="evidence-card" aria-label="Regulatory evidence overview">
          <div class="evidence-head">
            <div><i />LIVE EVIDENCE VIEW</div>
            <span>Sscrofa11.1</span>
          </div>
          <div class="locus">
            <small>FOCUS LOCUS</small>
            <strong>chr2:1,484,000–1,528,000</strong>
            <span>44.0 kb · IGF2 regulatory region</span>
          </div>
          <div class="track-ruler"><span>1.484M</span><i/><span>1.506M</span><i/><span>1.528M</span></div>
          <div class="tracks">
            <div class="track"><b>H3K27ac</b><span><i class="peak p1"/><i class="peak p2"/><i class="peak p3"/></span></div>
            <div class="track"><b>ATAC-seq</b><span><i class="signal s1"/><i class="signal s2"/></span></div>
            <div class="track"><b>Enhancer</b><span><i class="enhancer e1"/><i class="enhancer e2"/></span></div>
            <div class="track"><b>eRNA</b><span><i class="erna r1"/><i class="erna r2"/><i class="erna r3"/></span></div>
            <div class="track gene-track"><b>Target gene</b><span><i/><em>IGF2</em></span></div>
          </div>
          <div class="evidence-foot">
            <span><i class="green"/>Open chromatin</span>
            <span><i class="gold"/>Active enhancer</span>
            <span><i class="brown"/>Target gene</span>
          </div>
        </aside>
      </div>

      <div class="hero-facts">
        <div><span>REFERENCE ASSEMBLY</span><strong>Sscrofa11.1</strong></div>
        <div><span>DATA ENGINE</span><strong><i/>MySQL LIVE</strong></div>
        <div><span>IMPORT CATALOGUE</span><strong>18 data types</strong></div>
        <div><span>DATA GOVERNANCE</span><strong>Review · Versioning · Rollback</strong></div>
      </div>
    </section>

    <div class="page home-page">
      <section class="quick-section">
        <div class="section-heading">
          <div><p class="section-label">Explore database</p><h2>Explore the Research Data</h2></div>
          <p>A unified workflow for enhancer-centered search, annotation, genome browsing, and data export.</p>
        </div>
        <div class="quick-grid">
          <router-link v-for="item in quickLinks" :key="item.to" :to="item.to" class="quick-card card">
            <span class="quick-number">{{ item.n }}</span>
            <el-icon><component :is="item.icon" /></el-icon>
            <div><strong>{{ item.label }}</strong><small>{{ item.note }}</small></div>
            <b>↗</b>
          </router-link>
        </div>
      </section>

      <section class="stats-section">
        <div class="section-heading compact">
          <div><p class="section-label">Database statistics</p><h2>Current Data Overview</h2></div>
          <span class="live-badge"><i/>Current MySQL release</span>
        </div>
        <div class="metric-grid"><StatCard v-for="(item,i) in statistics" :key="item.label" v-bind="item" :index="i" /></div>
      </section>

      <section class="card tissue-atlas-card">
        <div class="atlas-heading">
          <div><p class="section-label">Pig tissue atlas</p><h2>Porcine Tissue Sampling Atlas</h2><p>Tissue-centered exploration connecting enhancer activity, eRNA expression, and candidate target genes.</p></div>
          <span class="atlas-count"><strong>30</strong><small>Tissue types</small></span>
        </div>
        <div class="atlas-layout">
          <figure>
            <img :src="pigTissueAtlas" alt="Porcine tissue and organ sampling map covering brain, adipose, muscle, digestive, and reproductive systems" />
            <figcaption>Major porcine tissues and organ sampling sites</figcaption>
          </figure>
          <aside>
            <p class="section-label">Tissue coverage</p>
            <h3>Coverage Across Major Physiological Systems</h3>
            <p>Evidence from multiple assays and samples is harmonized at the tissue level to support cross-filtering of tissue-specific enhancers.</p>
            <div class="atlas-groups">
              <span><b>01</b>Neural & endocrine</span>
              <span><b>02</b>Adipose & muscle</span>
              <span><b>03</b>Digestive & metabolic</span>
              <span><b>04</b>Immune & circulatory</span>
              <span><b>05</b>Reproductive</span>
            </div>
            <router-link to="/enhancers">Search enhancers by tissue <span>→</span></router-link>
          </aside>
        </div>
      </section>

      <section class="lower-grid">
        <article class="card intro-card">
          <div class="card-header"><h2>About the Database</h2><span class="tag">PERDB · v1.0</span></div>
          <div class="card-body">
            <p class="section-label">Research infrastructure</p>
            <h3>Integrated Infrastructure for Porcine Regulatory Genomics</h3>
            <p>Enhancers serve as the central entities linking genes, transcripts, tissue expression, multi-omics annotations, and regulatory networks. Search results and statistics update immediately after validated data are approved and imported.</p>
            <div class="feature-list">
              <div><b>01</b><span><strong>Unified Identifiers and Links</strong><small>Cross-linked enhancers, genes, transcripts, and annotation evidence</small></span></div>
              <div><b>02</b><span><strong>Standardized Data Stewardship</strong><small>Field templates, validation, role-based review, and transactional imports</small></span></div>
              <div><b>03</b><span><strong>Fully Traceable Releases</strong><small>Import history, backups, audit trails, and controlled rollback</small></span></div>
            </div>
          </div>
        </article>
        <article class="card chart-card">
          <div class="card-header"><div><h2>Enhancer Distribution by Tissue</h2><span class="meta-row">Major tissues · thousands of records</span></div><span class="chart-mark">TISSUE</span></div>
          <div ref="chartEl" class="chart"></div>
        </article>
        <article class="card news-card">
          <div class="card-header"><div><h2>Release Updates</h2><span class="meta-row">Data release notes</span></div><router-link to="/help">View Documentation →</router-link></div>
          <div class="news-list">
            <div v-for="(item,i) in announcements" :key="item.date"><span>0{{i+1}}</span><div><strong>{{ item.title }}</strong><time>{{ item.date }}</time></div></div>
          </div>
        </article>
      </section>
    </div>
  </div>
</template>

<style scoped lang="scss">
.hero { position: relative; min-height: 610px; color: #fff; background: linear-gradient(118deg,#052f23 0%,#075038 66%,#0b6845 100%); overflow: hidden; }
.hero::before { content: ""; position: absolute; inset: 0; opacity: .14; background-image: linear-gradient(rgba(255,255,255,.16) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.16) 1px,transparent 1px); background-size: 64px 64px; mask-image: linear-gradient(90deg,#000,transparent 78%); }
.hero::after { content: ""; position: absolute; inset: auto -12% -58% 43%; height: 560px; background: radial-gradient(ellipse,rgba(210,187,121,.18),transparent 66%); transform: rotate(-10deg); }
.hero-orbit { position: absolute; border: 1px solid rgba(235,220,177,.12); border-radius: 50%; pointer-events: none; }
.hero-orbit.one { width: 520px; height: 520px; right: -170px; top: -230px; box-shadow: 0 0 0 70px rgba(255,255,255,.018),0 0 0 140px rgba(255,255,255,.012); }
.hero-orbit.two { width: 240px; height: 240px; left: -130px; bottom: -110px; }
.hero-grid { position: relative; z-index: 2; width: min(1320px,calc(100% - 48px)); min-height: 508px; margin: auto; display: grid; grid-template-columns: minmax(0,1.15fr) minmax(420px,.75fr); gap: 76px; align-items: center; padding: 54px 0 42px; }
.university-chip { width: fit-content; padding: 7px 11px; display: flex; align-items: center; gap: 8px; color: #e4ecd8; border: 1px solid rgba(224,201,137,.38); border-radius: 999px; background: rgba(0,0,0,.08); font-size: 11px; letter-spacing: .05em; }
.university-chip i { width: 7px; height: 7px; border-radius: 50%; background: #d6b766; box-shadow: 0 0 0 4px rgba(214,183,102,.12); }
.university-chip span { color: #91b4a1; font: 9px ui-monospace,monospace; letter-spacing: .08em; }
.eyebrow { margin: 28px 0 13px; color: #91b6a2; font: 10px ui-monospace,monospace; letter-spacing: .15em; }
.hero h1 { margin: 0; font: 700 clamp(46px,4.7vw,68px)/1.16 "Noto Serif SC","Songti SC",serif; letter-spacing: .02em; }
.hero h1 em { color: #f0dfad; font-style: normal; }
.lead { max-width: 710px; margin: 22px 0 28px; color: #bdd1c6; font-size: 16px; line-height: 1.9; }
.hero :deep(.search-bar) { max-width: 780px; padding: 7px; border-radius: 11px; background: #fff; box-shadow: 0 18px 40px rgba(0,25,16,.24); }
.hero :deep(.el-input__wrapper) { min-height: 44px; box-shadow: none!important; }
.hero :deep(.el-button) { min-width: 112px; border-radius: 7px; box-shadow: none; }
.search-hints { margin-top: 15px; display: flex; align-items: center; gap: 7px; color: #87aa98; font-size: 11px; }
.search-hints span { margin-right: 3px; }
.search-hints button { padding: 4px 8px; color: #c7dbd0; background: rgba(255,255,255,.05); border: 1px solid rgba(255,255,255,.13); border-radius: 5px; cursor: pointer; }
.search-hints button:hover { color: #fff; border-color: rgba(224,201,137,.55); }
.evidence-card { position: relative; overflow: hidden; border: 1px solid rgba(221,235,226,.23); border-radius: 14px; background: rgba(3,38,27,.55); box-shadow: 0 24px 60px rgba(0,27,18,.24); backdrop-filter: blur(8px); }
.evidence-head { min-height: 50px; padding: 0 17px; display: flex; align-items: center; justify-content: space-between; color: #9cbdac; border-bottom: 1px solid rgba(255,255,255,.11); font: 9px ui-monospace,monospace; letter-spacing: .09em; }
.evidence-head div { display: flex; align-items: center; gap: 8px; }
.evidence-head i { width: 6px; height: 6px; border-radius: 50%; background: #70c796; box-shadow: 0 0 0 4px rgba(112,199,150,.12); }
.locus { padding: 18px 18px 14px; display: grid; gap: 5px; }
.locus small { color: #769d89; font: 8px ui-monospace,monospace; letter-spacing: .12em; }
.locus strong { color: #f5f7f3; font: 600 14px ui-monospace,monospace; }
.locus span { color: #86a895; font-size: 10px; }
.track-ruler { padding: 0 18px 8px 96px; display: flex; align-items: center; color: #648876; font: 7px ui-monospace,monospace; }
.track-ruler i { flex: 1; height: 1px; margin: 0 6px; background: rgba(255,255,255,.12); }
.tracks { padding: 0 18px 17px; display: grid; gap: 7px; }
.track { display: grid; grid-template-columns: 72px 1fr; align-items: center; gap: 7px; }
.track>b { color: #91ae9f; font: 8px ui-monospace,monospace; }
.track>span { position: relative; height: 23px; overflow: hidden; background: rgba(255,255,255,.035); border-left: 1px solid rgba(255,255,255,.12); }
.track i { position: absolute; display: block; bottom: 3px; }
.peak { width: 8%; background: #69ad87; clip-path: polygon(0 100%,18% 60%,38% 76%,58% 10%,78% 67%,100% 100%); }
.peak.p1 { left: 13%; height: 17px; }.peak.p2 { left: 48%; width: 14%; height: 21px; }.peak.p3 { left: 76%; height: 12px; }
.signal { height: 5px; border-radius: 5px; background: #7aa992; }.signal.s1{left:20%;width:24%}.signal.s2{left:61%;width:17%}
.enhancer { top: 7px; height: 9px; border-radius: 2px; background: #d1ad61; }.enhancer.e1{left:18%;width:19%}.enhancer.e2{left:58%;width:12%}
.erna { width: 3px; background: #bbd4c7; }.erna.r1{left:28%;height:13px}.erna.r2{left:62%;height:18px}.erna.r3{left:68%;height:10px}
.gene-track span i { left: 43%; top: 10px; width: 36%; height: 2px; background: #ba8b69; }
.gene-track span i::before,.gene-track span i::after { content:"";position:absolute;top:-3px;width:13px;height:8px;background:#ba8b69; }
.gene-track span i::before{left:12%}.gene-track span i::after{right:18%}
.gene-track em { position:absolute;right:4%;top:5px;color:#dfbd9f;font:8px ui-monospace,monospace;font-style:normal; }
.evidence-foot { min-height:45px;padding:0 17px;display:flex;align-items:center;gap:15px;color:#749783;border-top:1px solid rgba(255,255,255,.1);font-size:8px; }
.evidence-foot span { display:flex;align-items:center;gap:5px; }.evidence-foot i{width:6px;height:6px;border-radius:50%}.evidence-foot .green{background:#69ad87}.evidence-foot .gold{background:#d1ad61}.evidence-foot .brown{background:#ba8b69}
.hero-facts { position: relative; z-index: 3; width: min(1440px,calc(100% - 48px)); min-height: 102px; margin: auto; display: grid; grid-template-columns: repeat(4,1fr); border-top: 1px solid rgba(255,255,255,.16); }
.hero-facts>div { padding: 22px 28px; border-right: 1px solid rgba(255,255,255,.12); }
.hero-facts>div:first-child { border-left: 1px solid rgba(255,255,255,.12); }
.hero-facts span,.hero-facts strong{display:block}.hero-facts span{color:#719683;font:8px ui-monospace,monospace;letter-spacing:.12em}.hero-facts strong{margin-top:8px;color:#e7efe9;font-size:13px}.hero-facts strong i{display:inline-block;width:6px;height:6px;margin-right:7px;border-radius:50%;background:#67c393}
.home-page { display: grid; gap: 46px; }
.section-heading { display:flex;align-items:flex-end;justify-content:space-between;gap:30px;margin-bottom:18px; }
.section-heading h2 { margin:0;font:700 25px "Noto Serif SC","Songti SC",serif; }.section-heading>p{max-width:510px;margin:0;color:#6c7e75;line-height:1.7}.section-heading.compact{align-items:center}
.quick-grid { display:grid;grid-template-columns:repeat(5,1fr);gap:14px; }
.quick-card { position:relative;min-height:126px;padding:19px;display:grid;grid-template-columns:36px 1fr auto;gap:12px;align-items:center;overflow:hidden;transition:transform .2s,border-color .2s,box-shadow .2s; }
.quick-card::after { content:"";position:absolute;width:90px;height:90px;right:-55px;bottom:-55px;border:1px solid #d7e4dc;border-radius:50%; }
.quick-card:hover { transform:translateY(-4px);border-color:#9fc1ae;box-shadow:0 18px 35px rgba(10,65,44,.11); }
.quick-number { position:absolute;top:10px;right:12px;color:#b4c4bb;font:8px ui-monospace,monospace; }
.quick-card .el-icon { width:36px;height:36px;display:grid;place-items:center;color:#0b6b43;background:#e7f2eb;border-radius:9px;font-size:17px; }
.quick-card strong,.quick-card small{display:block}.quick-card strong{font-size:14px}.quick-card small{margin-top:7px;color:#788981;font-size:10px;line-height:1.4}.quick-card>b{z-index:1;color:#ae8d4b;font-size:16px}
.live-badge { display:inline-flex;align-items:center;gap:8px;color:#60776c;font-size:11px; }.live-badge i{width:7px;height:7px;border-radius:50%;background:#28a466;box-shadow:0 0 0 4px rgba(40,164,102,.1)}
.tissue-atlas-card { overflow:hidden; }
.atlas-heading { min-height:120px;padding:24px 28px;display:flex;align-items:center;justify-content:space-between;background:linear-gradient(110deg,#f8faf6,#edf5ef);border-bottom:1px solid #dce5df; }
.atlas-heading h2{margin:0;font:700 25px "Noto Serif SC","Songti SC",serif}.atlas-heading>div>p:last-child{margin:8px 0 0;color:#6d7e75}.atlas-count{display:flex;align-items:baseline;gap:8px;padding-left:28px;border-left:1px solid #cddbd2}.atlas-count strong{color:#0b6b43;font:700 37px Georgia,serif}.atlas-count small{color:#71847a}
.atlas-layout { display:grid;grid-template-columns:minmax(0,2.25fr) minmax(300px,.75fr); }
.atlas-layout figure { margin:0;padding:20px;border-right:1px solid #e1e8e3;background:#fff; }.atlas-layout img{display:block;width:100%;height:auto;aspect-ratio:16/9;object-fit:contain}.atlas-layout figcaption{margin-top:10px;color:#829189;font-size:9px;text-align:center}
.atlas-layout aside { padding:31px 27px;background:#f8faf7; }.atlas-layout aside h3{margin:7px 0 13px;font:700 21px/1.45 "Noto Serif SC","Songti SC",serif}.atlas-layout aside>p:not(.section-label){color:#677a70;line-height:1.85}.atlas-groups{display:grid;margin:22px 0;border-top:1px solid #dbe5de}.atlas-groups span{padding:11px 0;display:flex;gap:11px;border-bottom:1px solid #dbe5de;color:#466055;font-size:12px}.atlas-groups b{color:#b09150;font:9px ui-monospace,monospace}.atlas-layout aside>a{display:inline-flex;gap:10px;color:#075c3b;font-size:12px;font-weight:700}.atlas-layout aside>a span{color:#b08c46}
.lower-grid{display:grid;grid-template-columns:1.2fr .9fr;gap:18px}.intro-card{grid-row:span 2}.intro-card h3{margin:5px 0 13px;font:700 22px/1.55 "Noto Serif SC","Songti SC",serif}.intro-card .card-body>p:not(.section-label){color:#667970;line-height:1.9}.feature-list{margin-top:24px;border-top:1px solid #e2e9e4}.feature-list>div{display:flex;gap:16px;padding:16px 0;border-bottom:1px solid #e2e9e4}.feature-list b{color:#b18e4b;font:10px ui-monospace,monospace}.feature-list strong,.feature-list small{display:block}.feature-list small{margin-top:5px;color:#7b8b83}.chart{height:250px}.chart-mark{color:#9bae9f;font:8px ui-monospace,monospace;letter-spacing:.12em}.news-card .card-header a{color:#0b6b43;font-size:11px;font-weight:700}.news-list>div{display:flex;gap:14px;padding:15px 19px;border-bottom:1px solid #e9eeea}.news-list>div:last-child{border-bottom:0}.news-list>div>span{color:#b49451;font:9px ui-monospace,monospace}.news-list strong,.news-list time{display:block}.news-list strong{font-size:13px}.news-list time{margin-top:6px;color:#8a9891;font-size:9px}
@media(max-width:1120px){.hero-grid{grid-template-columns:1fr;gap:30px}.evidence-card{display:none}.hero{min-height:auto}.hero-grid{min-height:480px}.quick-grid{grid-template-columns:repeat(3,1fr)}.atlas-layout{grid-template-columns:1fr}.atlas-layout figure{border-right:0;border-bottom:1px solid #e1e8e3}}
@media(max-width:900px){.hero-grid,.hero-facts{width:calc(100% - 28px)}.hero-grid{padding-top:42px}.hero h1{font-size:45px}.hero-facts{grid-template-columns:1fr 1fr}.hero-facts>div{border-bottom:1px solid rgba(255,255,255,.12)}.section-heading{align-items:flex-start;flex-direction:column}.quick-grid{grid-template-columns:1fr 1fr}.lower-grid{grid-template-columns:1fr}.intro-card{grid-row:auto}}
@media(max-width:560px){.hero-grid{width:calc(100% - 22px)}.university-chip span{display:none}.hero h1{font-size:36px}.lead{font-size:14px}.search-hints{flex-wrap:wrap}.hero-facts{width:100%;grid-template-columns:1fr 1fr}.hero-facts>div{padding:16px}.quick-grid{grid-template-columns:1fr}.atlas-heading{align-items:flex-start;flex-direction:column;gap:20px}.atlas-count{padding:0;border:0}.atlas-layout aside{padding:24px 18px}}
</style>
