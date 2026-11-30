<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import DataTable from "../components/DataTable.vue";
import FilterPanel from "../components/FilterPanel.vue";
import SearchBar from "../components/SearchBar.vue";
import GenomeTrackMock from "../components/GenomeTrackMock.vue";
import { getGenes } from "../api/gene";
import type { Gene } from "../types";
const router = useRouter(),
  keyword = ref(""),
  chr = ref(""),
  geneType = ref(""),
  records = ref<Gene[]>([]),
  selected = ref<Gene | null>(null);
const filtered = computed(() =>
  records.value.filter((g) => {
    const q = keyword.value.toLowerCase();
    return (
      (!q || `${g.gene_id} ${g.gene_name}`.toLowerCase().includes(q)) &&
      (!chr.value || g.chr === chr.value) &&
      (!geneType.value || g.gene_type === geneType.value)
    );
  }),
);
onMounted(() =>
  getGenes({ page_size: 100 })
    .then(({ data }) => {
      records.value = data.items || [];
      selected.value = records.value[0] || null;
    })
    .catch(() => {}),
);
function reset() {
  keyword.value = "";
  chr.value = "";
  geneType.value = "";
}
function genome(row: Gene) {
  router.push({
    path: "/genome-browser",
    query: {
      locus: `${row.chr}:${Math.max(1, row.start_pos - 10000)}-${row.end_pos + 10000}`,
      gene_id: row.gene_name,
    },
  });
}
</script>
<template>
  <div class="page">
    <div class="page-heading">
      <div>
        <p class="section-label">Gene & transcript index</p>
        <h1>Genes and Transcripts</h1>
        <p>Explore transcripts, expression profiles, and associated enhancers from a gene-centric perspective.</p>
      </div>
      <div class="meta-row">
        <span class="tag">Gene-centric view</span><span>{{ records.length }} live MySQL records</span>
      </div>
    </div>
    <div class="split-layout">
      <FilterPanel title="Gene Filters" @reset="reset"
        ><div>
          <label>Tissue</label
          ><el-select placeholder="All tissues"
            ><el-option label="Skeletal muscle" value="muscle" /><el-option
              label="Liver"
              value="liver"
          /></el-select>
        </div>
        <div>
          <label>Gene ID</label
          ><el-input v-model="keyword" placeholder="ENSSSCG..." />
        </div>
        <div>
          <label>Gene Symbol</label
          ><el-input v-model="keyword" placeholder="IGF2" />
        </div>
        <div><label>Transcript ID</label><el-input placeholder="ENSST..." /></div>
        <div>
          <label>Chromosome</label
          ><el-select v-model="chr" placeholder="All chromosomes" clearable
            ><el-option
              v-for="n in 18"
              :key="n"
              :label="`chr${n}`"
              :value="`chr${n}`"
          /></el-select>
        </div>
        <div>
          <label>Gene Biotype</label
          ><el-select v-model="geneType" placeholder="All biotypes" clearable
            ><el-option
              label="protein_coding"
              value="protein_coding" /><el-option label="lncRNA" value="lncRNA"
          /></el-select>
        </div>
        <div>
          <label>Expression Range (TPM)</label
          ><el-slider range :model-value="[10, 80]" />
        </div>
        <div>
          <label>Number of Associated Enhancers</label
          ><el-input-number :min="0" :max="100" /></div
      ></FilterPanel>
      <div class="content-stack">
        <DataTable :rows="filtered"
          ><template #toolbar
            ><div class="toolbar">
              <SearchBar
                v-model="keyword"
                button-text="Search"
                placeholder="Search by gene ID, gene symbol, or transcript"
              /></div></template
          ><el-table-column prop="gene_id" label="Gene ID" min-width="160"
            ><template #default="s"
              ><button class="id-link" @click="selected = s.row">
                {{ s.row.gene_id }}
              </button></template
            ></el-table-column
          ><el-table-column prop="gene_name" label="Gene Symbol" width="115"
            ><template #default="s"
              ><strong>{{ s.row.gene_name }}</strong></template
            ></el-table-column
          ><el-table-column
            prop="chr"
            label="Chromosome"
            width="80"
          /><el-table-column prop="start_pos" label="Start" width="112"
            ><template #default="s">{{
              s.row.start_pos.toLocaleString()
            }}</template></el-table-column
          ><el-table-column prop="end_pos" label="End" width="112"
            ><template #default="s">{{
              s.row.end_pos.toLocaleString()
            }}</template></el-table-column
          ><el-table-column
            prop="transcript_count"
            label="Transcripts"
            width="90"
          /><el-table-column
            prop="enhancer_count"
            label="Enhancers"
            width="100"
          /><el-table-column label="Actions" width="235"
            ><template #default="s"
              ><el-button
                link
                type="primary"
                @click="
                  router.push({
                    path: '/detail',
                    query: { type: 'gene', id: s.row.gene_id },
                  })
                "
                >Details</el-button
              ><el-button link @click="genome(s.row)"
                >Genome Locus</el-button
              ><el-button link @click="router.push('/network')"
                >Network</el-button
              ></template
            ></el-table-column
          ></DataTable
        >
        <section v-if="selected" class="card">
          <div class="card-header">
            <div>
              <h2>{{ selected.gene_name }} · Gene Record Preview</h2>
              <span class="meta-row">{{ selected.gene_id }}</span>
            </div>
            <span class="tag">{{ selected.gene_type }}</span>
          </div>
          <div class="gene-preview">
            <div class="gene-info">
              <p class="section-label">Basic information</p>
              <dl class="data-list">
                <div>
                  <dt>Genomic Locus</dt>
                  <dd>
                    {{ selected.chr }}:{{
                      selected.start_pos.toLocaleString()
                    }}–{{ selected.end_pos.toLocaleString() }}
                  </dd>
                </div>
                <div>
                  <dt>Strand</dt>
                  <dd>{{ selected.strand }}</dd>
                </div>
                <div>
                  <dt>Transcripts</dt>
                  <dd>{{ selected.transcript_count }}</dd>
                </div>
                <div>
                  <dt>Associated Enhancers</dt>
                  <dd>{{ selected.enhancer_count }}</dd>
                </div>
              </dl>
            </div>
            <div class="gene-track">
              <p class="section-label">Simplified locus</p>
              <GenomeTrackMock
                :chromosome="selected.chr"
                :start="selected.start_pos"
                :end="selected.end_pos"
                :label="selected.gene_name"
              />
            </div>
            <div>
              <p class="section-label">Expression overview</p>
              <div class="expression">
                <div v-for="(x, i) in [72, 55, 86, 31, 44, 64]" :key="i">
                  <i :style="{ height: x + '%' }" /><span>{{
                    ["Muscle", "Liver", "Adipose", "Heart", "Brain", "Kidney"][i]
                  }}</span>
                </div>
              </div>
              <p class="evidence">eQTL / regulatory evidence: <b>6 demonstration records</b></p>
            </div>
          </div>
        </section>
        <section v-if="selected" class="preview-grid">
          <article class="card preview-card">
            <h3>Associated Transcripts</h3>
            <p v-for="n in 3" :key="n">
              ENSST00000{{ n }} <span class="tag">Protein coding</span>
            </p>
          </article>
          <article class="card preview-card">
            <h3>Associated Enhancers</h3>
            <p v-for="n in 3" :key="n">
              PERE00000{{ n }} · {{ n * 12 }} kb from TSS
            </p>
          </article>
          <article class="card preview-card">
            <h3>Regulatory Evidence</h3>
            <p>Tissue co-expression · Chromatin accessibility · Proximity association</p>
            <el-button plain @click="$router.push('/network')"
              >Open Network View</el-button
            >
          </article>
        </section>
      </div>
    </div>
  </div>
</template>
<style scoped>
.id-link {
  color: #254c45;
  background: none;
  border: 0;
  font:
    600 11px ui-monospace,
    monospace;
  cursor: pointer;
}
.gene-preview {
  display: grid;
  grid-template-columns: 0.75fr 1.3fr 0.75fr;
  gap: 24px;
  padding: 18px;
}
.gene-info,
.gene-track {
  padding-right: 24px;
  border-right: 1px solid #e2e5e6;
}
.expression {
  height: 120px;
  display: flex;
  align-items: end;
  gap: 9px;
  border-bottom: 1px solid #bfc5c7;
}
.expression div {
  height: 100%;
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: end;
  align-items: center;
  gap: 6px;
}
.expression i {
  display: block;
  width: 100%;
  background: #435e58;
}
.expression span {
  font-size: 10px;
  color: #70797d;
}
.evidence {
  color: #70797d;
  font-size: 11px;
}
.evidence b {
  color: #2a3739;
}
.preview-card p {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid #eceeef;
  padding-bottom: 8px;
}
@media (max-width: 1000px) {
  .gene-preview {
    grid-template-columns: 1fr;
  }
  .gene-info,
  .gene-track {
    border: 0;
    padding: 0;
  }
}
</style>
