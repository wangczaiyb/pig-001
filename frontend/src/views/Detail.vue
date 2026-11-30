<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import GenomeTrackMock from "../components/GenomeTrackMock.vue";
import { getEnhancer } from "../api/enhancer";
import { getGene } from "../api/gene";
import type { Enhancer, Gene } from "../types";
const route = useRoute(),
  router = useRouter();
const type = computed(() => String(route.query.type || "enhancer"));
const isGene = computed(() => type.value === "gene");
const id = computed(() => String(route.query.id || ""));
const enhancer = ref<Enhancer>({ enh_id:'—',chr:'chr1',start_pos:1,end_pos:2,length:1,tissue_count:0,tsi:0,confidence:0,category:'unclassified',target_genes:[] });
const gene = ref<Gene>({ gene_id:'—',gene_name:'—',chr:'chr1',start_pos:1,end_pos:2,strand:'+',gene_type:'unclassified',transcript_count:0,enhancer_count:0 });
const title = computed(() =>
  isGene.value ? gene.value.gene_name : enhancer.value.enh_id,
);
const locus = computed(() =>
  isGene.value
    ? `${gene.value.chr}:${Math.max(1, gene.value.start_pos - 10000)}-${gene.value.end_pos + 10000}`
    : `${enhancer.value.chr}:${Math.max(1, enhancer.value.start_pos - 10000)}-${enhancer.value.end_pos + 10000}`,
);
function openGenome() {
  router.push({
    path: "/genome-browser",
    query: {
      locus: locus.value,
      [isGene.value ? "gene_id" : "enhancer_id"]: title.value,
    },
  });
}
function download() {
  const payload = isGene.value ? gene.value : enhancer.value;
  const url = URL.createObjectURL(new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' }));
  const link = document.createElement('a'); link.href=url; link.download=`${id.value || 'record'}.json`; link.click(); URL.revokeObjectURL(url);
  ElMessage.success("The current MySQL record has been exported as JSON.");
}
watch([id,isGene], async()=>{
  if(!id.value)return
  try {
    if(isGene.value) gene.value=(await getGene(id.value)).data
    else enhancer.value=(await getEnhancer(id.value)).data
  } catch { ElMessage.error('The requested database record was not found.') }
},{immediate:true})
</script>
<template>
  <div class="page">
    <div class="breadcrumb">
      <router-link to="/">Home</router-link><span>/</span
      ><router-link :to="isGene ? '/genes' : '/enhancers'">{{
        isGene ? "Genes & Transcripts" : "Enhancer Search"
      }}</router-link
      ><span>/</span><b>{{ title }}</b>
    </div>
    <section class="record-head">
      <div>
        <p class="section-label">
          {{ isGene ? "Gene record" : "Enhancer record" }}
        </p>
        <h1>{{ title }}</h1>
        <p>{{ id }} · Reference assembly Sscrofa11.1</p>
      </div>
      <div class="head-actions">
        <span class="status">● MySQL live record</span
        ><el-button @click="router.push('/network')">View in Network</el-button
        ><el-button type="primary" @click="download">Download Record</el-button>
      </div>
    </section>
    <div class="detail-layout">
      <main class="content-stack">
        <section class="card">
          <div class="card-header">
            <h2>Core Information</h2>
            <span class="tag">{{ isGene ? "Gene" : "Enhancer" }}</span>
          </div>
          <div class="info-grid" v-if="!isGene">
            <div>
              <small>Enhancer ID</small><strong>{{ enhancer.enh_id }}</strong>
            </div>
            <div>
              <small>Chromosome</small><strong>{{ enhancer.chr }}</strong>
            </div>
            <div>
              <small>Start</small
              ><strong>{{ enhancer.start_pos.toLocaleString() }}</strong>
            </div>
            <div>
              <small>End</small
              ><strong>{{ enhancer.end_pos.toLocaleString() }}</strong>
            </div>
            <div>
              <small>Length</small><strong>{{ enhancer.length }} bp</strong>
            </div>
            <div>
              <small>Category</small><strong>{{ enhancer.category }}</strong>
            </div>
          </div>
          <div class="info-grid" v-else>
            <div>
              <small>Gene ID</small><strong>{{ gene.gene_id }}</strong>
            </div>
            <div>
              <small>Gene Symbol</small><strong>{{ gene.gene_name }}</strong>
            </div>
            <div>
              <small>Chromosome</small><strong>{{ gene.chr }}</strong>
            </div>
            <div>
              <small>Strand</small><strong>{{ gene.strand }}</strong>
            </div>
            <div>
              <small>Gene Biotype</small><strong>{{ gene.gene_type }}</strong>
            </div>
            <div>
              <small>Transcripts</small
              ><strong>{{ gene.transcript_count }}</strong>
            </div>
          </div>
        </section>
        <section class="card">
          <div class="card-header">
            <div>
              <h2>Genome Browser Locus</h2>
              <span class="meta-row">{{ locus }} · Sscrofa11.1</span>
            </div>
            <el-button type="primary" @click="openGenome"
              >Open in Genome Browser</el-button
            >
          </div>
          <div class="card-body">
            <GenomeTrackMock
              :chromosome="isGene ? gene.chr : enhancer.chr"
              :start="isGene ? gene.start_pos : enhancer.start_pos - 15000"
              :end="isGene ? gene.end_pos : enhancer.end_pos + 15000"
              :label="title"
            />
          </div>
        </section>
        <section class="two-col">
          <article class="card">
            <div class="card-header"><h2>Tissue Specificity</h2></div>
            <div class="card-body">
              <div
                class="tissue-bars"
                v-for="(v, k) in {
                  'Skeletal muscle': 92,
                  Adipose: 76,
                  Liver: 54,
                  Heart: 38,
                  Brain: 24,
                }"
                :key="k"
              >
                <span>{{ k }}</span
                ><i><em :style="{ width: v + '%' }" /></i><b>{{ v }}</b>
              </div>
            </div>
          </article>
          <article class="card">
            <div class="card-header"><h2>eRNA Expression</h2></div>
            <div class="card-body erna">
              <div v-for="(v, i) in [42, 72, 55, 84, 34, 62, 48, 77]" :key="i">
                <i :style="{ height: v + '%' }" /><span>S{{ i + 1 }}</span>
              </div>
            </div>
          </article>
        </section>
        <section class="card">
          <div class="card-header">
            <h2>Multi-omics Annotations</h2>
            <router-link to="/multiomics">Open Annotation Explorer →</router-link>
          </div>
          <div class="annotation-grid">
            <div>
              <span>CpG</span><strong>12</strong><small>Candidate sites</small>
            </div>
            <div><span>SNP</span><strong>4</strong><small>Demonstration variants</small></div>
            <div>
              <span>TE</span><strong>LINE</strong><small>Transposable element class</small>
            </div>
            <div>
              <span>TFBS</span><strong>18</strong><small>Predicted binding sites</small>
            </div>
            <div>
              <span>SE</span><strong>No</strong><small>Super-enhancer</small>
            </div>
          </div>
        </section>
      </main>
      <aside class="content-stack">
        <section class="card">
          <div class="card-header"><h3>Associated Genes / Transcripts</h3></div>
          <div class="related">
            <button
              v-for="(g, i) in isGene
                ? ['ENSST000201', 'ENSST000202', 'ENSST000203']
                : enhancer.target_genes"
              :key="g"
            >
              <span>0{{ i + 1 }}</span
              ><strong>{{ g }}</strong
              ><small>{{ isGene ? "Transcript" : "Target gene" }} →</small>
            </button>
          </div>
        </section>
        <section class="card">
          <div class="card-header"><h3>Record Quality</h3></div>
          <div class="card-body">
            <dl class="data-list">
              <div>
                <dt>Confidence</dt>
                <dd>{{ isGene ? "0.91" : enhancer.confidence }}</dd>
              </div>
              <div>
                <dt>Evidence Types</dt>
                <dd>3 classes</dd>
              </div>
              <div>
                <dt>Data Release</dt>
                <dd>2026.07</dd>
              </div>
              <div>
                <dt>Status</dt>
                <dd>Demonstration</dd>
              </div>
            </dl>
            <el-progress
              :percentage="isGene ? 91 : Math.round(enhancer.confidence * 100)"
              :stroke-width="7"
            />
          </div>
        </section>
        <section class="card network-entry">
          <span>REGULATORY NETWORK</span>
          <h3>Explore the Regulatory Network</h3>
          <p>Inspect neighboring TFs, eRNAs, enhancers, and target genes.</p>
          <el-button type="primary" @click="router.push('/network')"
            >Open Network Explorer</el-button
          >
        </section>
        <section class="card">
          <div class="card-header"><h3>External Resources</h3></div>
          <div class="external">
            <a>Ensembl <span>Pending →</span></a
            ><a>UCSC Genome Browser <span>Pending →</span></a
            ><a>NCBI Gene <span>Pending →</span></a>
          </div>
        </section>
      </aside>
    </div>
  </div>
</template>
<style scoped>
.breadcrumb {
  display: flex;
  gap: 8px;
  margin-bottom: 18px;
  color: #7d868a;
  font-size: 11px;
}
.breadcrumb b {
  color: #364145;
}
.record-head {
  margin-bottom: 18px;
  padding: 29px 30px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: linear-gradient(120deg, #052f23, #0a6843);
  color: #fff;
  border-left: 5px solid #c8a45a;
  border-radius: 12px;
  box-shadow: 0 16px 38px rgba(7, 61, 44, .13);
}
.record-head .section-label {
  color: #d7b968;
}
.record-head h1 {
  margin: 4px 0 7px;
  font:
    600 30px Georgia,
    "Noto Serif SC",
    serif;
}
.record-head p {
  margin: 0;
  color: #a9c4b6;
  font:
    11px ui-monospace,
    monospace;
}
.head-actions {
  display: flex;
  align-items: center;
  gap: 9px;
}
.status {
  margin-right: 8px;
  color: #c4d8cd;
  font-size: 11px;
}
.detail-layout {
  display: grid;
  grid-template-columns: 1fr 300px;
  gap: 18px;
  align-items: start;
}
.info-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
}
.info-grid div {
  padding: 18px;
  border-right: 1px solid #e4e7e8;
  border-bottom: 1px solid #e4e7e8;
}
.info-grid div:nth-child(3n) {
  border-right: 0;
}
.info-grid small,
.info-grid strong {
  display: block;
}
.info-grid small {
  margin-bottom: 8px;
  color: #7e878b;
}
.info-grid strong {
  font:
    600 14px ui-monospace,
    monospace;
}
.two-col {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 18px;
}
.tissue-bars {
  display: grid;
  grid-template-columns: 50px 1fr 25px;
  gap: 8px;
  align-items: center;
  margin: 11px 0;
  font-size: 11px;
}
.tissue-bars i {
  height: 7px;
  background: #e9ebec;
}
.tissue-bars em {
  display: block;
  height: 100%;
  background: #435f59;
}
.tissue-bars b {
  font:
    10px ui-monospace,
    monospace;
}
.erna {
  height: 180px;
  display: flex;
  align-items: end;
  gap: 10px;
}
.erna div {
  flex: 1;
  height: 100%;
  display: flex;
  flex-direction: column;
  justify-content: end;
  align-items: center;
}
.erna i {
  width: 100%;
  max-width: 25px;
  background: #526a65;
}
.erna span {
  margin-top: 5px;
  color: #8a9295;
  font-size: 9px;
}
.annotation-grid {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
}
.annotation-grid div {
  padding: 18px;
  border-right: 1px solid #e4e7e8;
}
.annotation-grid div:last-child {
  border: 0;
}
.annotation-grid span,
.annotation-grid strong,
.annotation-grid small {
  display: block;
}
.annotation-grid span {
  color: #81908c;
  font:
    10px ui-monospace,
    monospace;
}
.annotation-grid strong {
  margin: 8px 0;
  font:
    600 22px Georgia,
    serif;
}
.annotation-grid small {
  color: #818a8e;
}
.related button {
  width: 100%;
  padding: 13px 15px;
  display: grid;
  grid-template-columns: 25px 1fr auto;
  gap: 6px;
  text-align: left;
  background: #fff;
  border: 0;
  border-bottom: 1px solid #e7e9ea;
  cursor: pointer;
}
.related button:hover {
  background: #f4f7f6;
}
.related span {
  color: #9aa2a5;
  font:
    9px ui-monospace,
    monospace;
}
.related small {
  color: #788286;
}
.network-entry {
  padding: 20px;
  background: #eaf0ee;
}
.network-entry > span {
  color: #688078;
  font:
    9px ui-monospace,
    monospace;
  letter-spacing: 0.1em;
}
.network-entry h3 {
  margin: 12px 0 8px;
  font:
    600 18px Georgia,
    "Noto Serif SC",
    serif;
}
.network-entry p {
  color: #66746f;
  line-height: 1.6;
}
.external a {
  display: flex;
  justify-content: space-between;
  padding: 13px 15px;
  border-bottom: 1px solid #e6e8e9;
  font-size: 11px;
}
.external span {
  color: #8a9296;
}
@media (max-width: 1000px) {
  .detail-layout {
    grid-template-columns: 1fr;
  }
  .two-col {
    grid-template-columns: 1fr;
  }
}
</style>
