<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import DataTable from "../components/DataTable.vue";
import FilterPanel from "../components/FilterPanel.vue";
import SearchBar from "../components/SearchBar.vue";
import GenomeTrackMock from "../components/GenomeTrackMock.vue";
import { getEnhancers } from "../api/enhancer";
import type { Enhancer } from "../types";
const route = useRoute(),
  router = useRouter();
const keyword = ref(String(route.query.keyword || ""));
const tissue = ref("");
const chr = ref("");
const confidence = ref([70, 100]);
const records = ref<Enhancer[]>([]);
const selected = ref<Enhancer | null>(null);
const filtered = computed(() =>
  records.value.filter((x) => {
    const q = keyword.value.toLowerCase();
    return (
      (!q ||
        [x.enh_id, x.chr, ...x.target_genes]
          .join(" ")
          .toLowerCase()
          .includes(q)) &&
      (!chr.value || x.chr === chr.value)
    );
  }),
);
onMounted(() =>
  getEnhancers({ page_size: 100 })
    .then(({ data }) => {
      records.value = data.items || [];
      selected.value = records.value[0] || null;
    })
    .catch(() => {}),
);
function reset() {
  keyword.value = "";
  tissue.value = "";
  chr.value = "";
  confidence.value = [70, 100];
}
function detail(id: string) {
  router.push({ path: "/detail", query: { type: "enhancer", id } });
}
function genome(row: Enhancer) {
  router.push({
    path: "/genome-browser",
    query: {
      locus: `${row.chr}:${Math.max(1, row.start_pos - 10000)}-${row.end_pos + 10000}`,
      enhancer_id: row.enh_id,
    },
  });
}
</script>
<template>
  <div class="page">
    <div class="page-heading">
      <div>
        <p class="section-label">Enhancer catalogue</p>
        <h1>Enhancer Search</h1>
        <p>Browse candidate regulatory elements by genomic location, tissue specificity, and confidence.</p>
      </div>
      <div class="meta-row">
        <span class="tag">Sscrofa11.1</span
        ><span>Live MySQL data · {{ records.length.toLocaleString() }} current results</span>
      </div>
    </div>
    <div class="split-layout">
      <FilterPanel title="Enhancer Filters" @reset="reset"
        ><div>
          <label>Tissue</label
          ><el-select v-model="tissue" placeholder="All tissues"
            ><el-option label="Skeletal muscle" value="Skeletal muscle" /><el-option
              label="Adipose" value="Adipose" /><el-option label="Liver" value="Liver"
          /></el-select>
        </div>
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
        <div class="coords">
          <div><label>Start Coordinate</label><el-input placeholder="1,000,000" /></div>
          <div><label>End Coordinate</label><el-input placeholder="2,000,000" /></div>
        </div>
        <div>
          <label>Enhancer ID</label
          ><el-input v-model="keyword" placeholder="PERE000001" />
        </div>
        <div><label>Gene Symbol / Keyword</label><el-input placeholder="IGF2" /></div>
        <div>
          <label>Confidence Range {{ confidence[0] }}% – {{ confidence[1] }}%</label
          ><el-slider v-model="confidence" range />
        </div>
        <div>
          <label>Tissue Specificity Category</label
          ><el-checkbox-group
            ><el-checkbox label="Tissue-specific" /><el-checkbox
              label="Broadly active" /><el-checkbox label="Super-enhancer"
          /></el-checkbox-group></div
      ></FilterPanel>
      <div class="content-stack">
        <DataTable :rows="filtered" :total="filtered.length"
          ><template #toolbar
            ><div class="toolbar">
              <SearchBar
                v-model="keyword"
                button-text="Search"
                placeholder="Search by enhancer ID, target gene, or locus"
              /><el-button>Export Results</el-button>
            </div></template
          ><el-table-column prop="enh_id" label="Enhancer ID" min-width="128"
            ><template #default="s"
              ><button class="id-link" @click="selected = s.row">
                {{ s.row.enh_id }}
              </button></template
            ></el-table-column
          ><el-table-column
            prop="chr"
            label="Chromosome"
            width="78"
          /><el-table-column prop="start_pos" label="Start" width="112"
            ><template #default="s">{{
              s.row.start_pos.toLocaleString()
            }}</template></el-table-column
          ><el-table-column prop="end_pos" label="End" width="112"
            ><template #default="s">{{
              s.row.end_pos.toLocaleString()
            }}</template></el-table-column
          ><el-table-column
            prop="length"
            label="Length"
            width="72"
          /><el-table-column
            prop="tissue_count"
            label="Tissues"
            width="72"
          /><el-table-column
            prop="tsi"
            label="TSI"
            width="70"
          /><el-table-column prop="confidence" label="Confidence" width="105"
            ><template #default="s"
              ><el-progress
                :percentage="Math.round(s.row.confidence * 100)"
                :show-text="false"
                :stroke-width="5" /></template></el-table-column
          ><el-table-column label="Actions" min-width="255" fixed="right"
            ><template #default="s"
              ><el-button link type="primary" @click="detail(s.row.enh_id)"
                >Details</el-button
              ><el-button link @click="genome(s.row)">Genome</el-button
              ><el-button link @click="$router.push('/multiomics')"
                >Annotations</el-button
              ><el-button link @click="$router.push('/network')"
                >Network</el-button
              ></template
            ></el-table-column
          ></DataTable
        >
        <section v-if="selected" class="card">
          <div class="card-header">
            <div>
              <h2>Record Preview · {{ selected.enh_id }}</h2>
              <span class="meta-row"
                >{{ selected.chr }}:{{ selected.start_pos.toLocaleString() }}–{{
                  selected.end_pos.toLocaleString()
                }}</span
              >
            </div>
            <span class="tag">{{ selected.category }}</span>
          </div>
          <div class="preview-body">
            <div class="track-box">
              <p class="section-label">Genome position</p>
              <GenomeTrackMock
                :chromosome="selected.chr"
                :start="selected.start_pos - 10000"
                :end="selected.end_pos + 10000"
                :label="selected.enh_id"
              />
            </div>
            <div class="summary-box">
              <p class="section-label">Tissue profile</p>
              <div class="tissues">
                <span
                  v-for="(v, k) in { 'Skeletal muscle': 92, Adipose: 74, Liver: 43, Heart: 36 }"
                  :key="k"
                  ><b>{{ k }}</b
                  ><i><em :style="{ width: v + '%' }" /></i
                ></span>
              </div>
            </div>
            <div>
              <p class="section-label">Top target genes</p>
              <ol>
                <li v-for="(g, i) in selected.target_genes" :key="g">
                  <b>0{{ i + 1 }}</b
                  ><strong>{{ g }}</strong
                  ><small>Candidate association</small>
                </li>
              </ol>
              <a class="external">Ensembl / UCSC links pending production coordinates →</a>
            </div>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>
<style scoped lang="scss">
.coords {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}
.id-link {
  color: #254c45;
  background: none;
  border: 0;
  font:
    600 12px ui-monospace,
    monospace;
  cursor: pointer;
}
.preview-body {
  display: grid;
  grid-template-columns: 1.2fr 0.75fr 0.7fr;
  gap: 24px;
  padding: 18px;
}
.track-box,
.summary-box {
  border-right: 1px solid #e3e5e6;
  padding-right: 24px;
}
.tissues {
  display: grid;
  gap: 13px;
}
.tissues span {
  display: grid;
  grid-template-columns: 50px 1fr;
  align-items: center;
  gap: 8px;
  color: #596268;
  font-size: 11px;
}
.tissues i {
  height: 6px;
  background: #e9ebec;
}
.tissues em {
  display: block;
  height: 100%;
  background: #526a65;
}
ol {
  list-style: none;
  padding: 0;
  margin: 0;
}
li {
  display: grid;
  grid-template-columns: 24px 1fr auto;
  gap: 7px;
  padding: 8px 0;
  border-bottom: 1px solid #eceeef;
}
li b {
  color: #9ba3a6;
  font:
    10px ui-monospace,
    monospace;
}
li small {
  color: #90989b;
}
.external {
  display: block;
  margin-top: 14px;
  color: #3d625b;
  font-size: 11px;
}
@media (max-width: 1000px) {
  .preview-body {
    grid-template-columns: 1fr;
  }
  .track-box,
  .summary-box {
    border: 0;
    padding: 0;
  }
}
</style>
