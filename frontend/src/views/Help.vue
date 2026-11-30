<script setup lang="ts">
import { computed, ref } from 'vue'
import { Search } from '@element-plus/icons-vue'

const keyword = ref('')
const active = ref('Getting Started')
const categories = ['Getting Started','Search Guide','Data Import','Network Visualization','Frequently Asked Questions','Contact Us']
const faqs = [
  { q:'How do I search for enhancers by genomic coordinates?', a:'Open Enhancer Search, select a chromosome, and enter the start and end coordinates. Results are retrieved directly from the current MySQL research database.' },
  { q:'What do TSI and confidence represent?', a:'A tissue specificity index (TSI) closer to 1 indicates activity concentrated in fewer tissues. Confidence prioritizes eRNA evidence scores and uses conservation scores when eRNA evidence is unavailable.' },
  { q:'How are newly imported data published on the website?', a:'A researcher uploads and validates a file, then submits it for review. Once an administrator approves the import, the enhancer, gene, multi-omics, and network services immediately query the new database version.' },
  { q:'Does a BED file require a header?', a:'No. Download the BED template for the selected data type to view the required column order. CSV and TSV files use header-based automatic mapping.' },
  { q:'Can a failed import affect existing data?', a:'No. A failed validation cannot be submitted. Production writes run in a single database transaction and are rolled back on error. Every successful version also receives a SHA256-verified backup.' }
]
const shown = computed(() => faqs.filter(x => !keyword.value || `${x.q}${x.a}`.includes(keyword.value)))
const guides = [
  { n:'01', title:'Search the Database', text:'Locate records using an enhancer ID, gene symbol, or genomic coordinates.', to:'/enhancers' },
  { n:'02', title:'Import Data', text:'Download a template, upload BED or TSV data, validate the file, and submit it for administrative review.', to:'/admin/data' },
  { n:'03', title:'Explore Networks', text:'Inspect imported network nodes, edges, first-order neighbors, and relationship confidence.', to:'/network' }
]
</script>

<template>
  <div>
    <section class="help-hero">
      <div>
        <p class="section-label">NEAU · Documentation</p>
        <h1>Help and Documentation</h1>
        <p>Guidance for database search, upload validation, version management, and data downloads.</p>
        <el-input v-model="keyword" :prefix-icon="Search" size="large" placeholder="Search the documentation, e.g., coordinate search, BED upload, or version rollback" clearable/>
      </div>
    </section>
    <div class="page help-layout">
      <aside class="card nav-card">
        <div class="card-header"><h2>Documentation Topics</h2></div>
        <button v-for="(c,i) in categories" :key="c" :class="{active:c===active}" @click="active=c"><span>0{{i+1}}</span>{{c}}</button>
      </aside>
      <main class="content-stack">
        <section>
          <p class="section-label">User guides</p>
          <div class="guide-grid">
            <router-link v-for="g in guides" :key="g.n" :to="g.to" class="card guide"><span>{{g.n}}</span><h2>{{g.title}}</h2><p>{{g.text}}</p><b>Open Guide →</b></router-link>
          </div>
        </section>
        <section class="card faq">
          <div class="card-header"><div><h2>Frequently Asked Questions</h2><span class="meta-row">{{shown.length}} entries</span></div><span class="tag">FAQ</span></div>
          <el-collapse accordion>
            <el-collapse-item v-for="(item,i) in shown" :key="item.q" :name="i">
              <template #title><span class="qnum">Q{{String(i+1).padStart(2,'0')}}</span><strong>{{item.q}}</strong></template>
              <p>{{item.a}}</p>
            </el-collapse-item>
          </el-collapse>
          <div v-if="!shown.length" class="empty-note">No matching documentation was found. Try a different keyword.</div>
        </section>
      </main>
      <aside class="content-stack right">
        <section class="card"><div class="card-header"><h3>Contact Us</h3></div><div class="card-body"><p>Platform feedback and data collaboration enquiries</p><a>perdb@example.edu.cn</a><small>Monday–Friday, 09:00–17:00 China Standard Time</small></div></section>
        <section class="card"><div class="card-header"><h3>Release Notes</h3></div><div class="card-body timeline"><div><i/><strong>2026.07</strong><p>Data import and live-query workflow released</p></div><div><i/><strong>2026.06</strong><p>Network views and annotation schema finalized</p></div><div><i/><strong>2026.05</strong><p>Project architecture established</p></div></div></section>
        <section class="card"><div class="card-header"><h3>Quick Links</h3></div><div class="links"><router-link to="/enhancers">Enhancer Search <span>→</span></router-link><router-link to="/network">Network Visualization <span>→</span></router-link><router-link to="/downloads">Data Downloads <span>→</span></router-link></div></section>
      </aside>
    </div>
  </div>
</template>

<style scoped>
.help-hero{position:relative;color:#fff;background:linear-gradient(120deg,#052f23,#0a6843);overflow:hidden}.help-hero:before{content:"";position:absolute;inset:0;opacity:.12;background-image:linear-gradient(rgba(255,255,255,.16) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.16) 1px,transparent 1px);background-size:58px 58px}.help-hero:after{content:"";position:absolute;width:420px;height:420px;right:-180px;top:-280px;border:1px solid rgba(255,255,255,.14);border-radius:50%;box-shadow:0 0 0 60px rgba(255,255,255,.02)}
.help-hero>div{position:relative;z-index:1;max-width:900px;margin:auto;padding:58px 24px 64px;text-align:center}.help-hero .section-label{color:#d7b968}.help-hero h1{margin:6px 0 11px;font:700 39px "Noto Serif SC","Songti SC",serif}.help-hero p{color:#bdd1c6}.help-hero .el-input{max-width:700px;margin-top:20px}.help-hero :deep(.el-input__wrapper){min-height:48px;box-shadow:0 18px 38px rgba(0,25,16,.2)!important}
.help-layout{display:grid;grid-template-columns:220px 1fr 255px;gap:20px;align-items:start}.nav-card{overflow:hidden}.nav-card button{width:100%;height:50px;padding:0 16px;display:flex;gap:11px;align-items:center;background:#fff;border:0;border-bottom:1px solid #e3ebe6;color:#586e63;cursor:pointer}.nav-card button.active,.nav-card button:hover{background:#edf6f0;color:#075c3b}.nav-card button.active{border-left:3px solid #0b6b43;font-weight:700}.nav-card span{color:#b09553;font:8px ui-monospace,monospace}
.guide-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}.guide{min-height:200px;padding:20px;position:relative;overflow:hidden;transition:transform .2s,box-shadow .2s}.guide:after{content:"";position:absolute;width:80px;height:80px;right:-48px;bottom:-48px;border:14px solid rgba(11,107,67,.035);border-radius:50%}.guide:hover{transform:translateY(-3px);box-shadow:0 17px 32px rgba(10,65,44,.1)}.guide>span{color:#b0904e;font:9px ui-monospace,monospace}.guide h2{margin:27px 0 9px;color:#1b4132;font:700 19px "Noto Serif SC","Songti SC",serif}.guide p{color:#6d7f75;line-height:1.75;font-size:11px}.guide b{position:absolute;bottom:20px;color:#0b6b43;font-size:10px}
.faq{overflow:hidden}.faq :deep(.el-collapse){border:0}.faq :deep(.el-collapse-item__header){padding:0 20px;min-height:60px;color:#29493c}.faq :deep(.el-collapse-item__content){padding:0 24px 20px 64px;color:#66796f;line-height:1.85}.qnum{margin-right:15px;color:#b08f4e;font:9px ui-monospace,monospace}.right p{color:#6e8177;line-height:1.65}.right a{display:block;color:#0b6b43;font-weight:700}.right small{display:block;margin-top:8px;color:#8c9a93}.timeline{padding-left:28px}.timeline div{position:relative;padding:0 0 15px 18px;border-left:1px solid #cddbd2}.timeline i{position:absolute;left:-4px;top:2px;width:7px;height:7px;border-radius:50%;background:#0b6b43;box-shadow:0 0 0 3px #e5f1e9}.timeline strong{color:#a78645;font:9px ui-monospace,monospace}.timeline p{margin:5px 0;font-size:10px}.links a{display:flex;justify-content:space-between;padding:14px 17px;border-bottom:1px solid #e5ece7;font-size:11px}.links a:hover{color:#075c3b;background:#f2f8f4}
@media(max-width:1100px){.help-layout{grid-template-columns:190px 1fr}.right{grid-column:1/-1;grid-template-columns:repeat(3,1fr)}}@media(max-width:800px){.help-layout{grid-template-columns:1fr}.guide-grid,.right{grid-template-columns:1fr}}
</style>
