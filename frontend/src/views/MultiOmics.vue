<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import DataTable from "../components/DataTable.vue";
import FilterPanel from "../components/FilterPanel.vue";
import SearchBar from "../components/SearchBar.vue";
import { getAnnotations } from "../api/annotation";
import type { Annotation } from "../types";
const router = useRouter(),
  keyword = ref(""),
  tissue = ref(""),
  chr = ref(""),
  superOnly = ref(false),
  records = ref<Annotation[]>([]),
  selected = ref<Annotation | null>(null);
const filtered = computed(() =>
  records.value.filter(
    (x) =>
      (!keyword.value ||
        x.enh_id.toLowerCase().includes(keyword.value.toLowerCase())) &&
      (!tissue.value || x.tissue === tissue.value) &&
      (!superOnly.value || x.is_super_enhancer),
  ),
);
onMounted(() =>
  getAnnotations()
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
  superOnly.value = false;
}
function genome(row: Annotation) {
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
        <p class="section-label">Multi-omics annotation</p>
        <h1>Multi-omics Annotations</h1>
        <p>Integrated CpG, SNP, transposable element, super-enhancer, and TFBS annotations for candidate enhancers.</p>
      </div>
      <span class="tag">Annotation schema v0.1</span>
    </div>
    <div class="split-layout">
      <FilterPanel title="Annotation Filters" @reset="reset"
        ><div>
          <label>Tissue</label
          ><el-select v-model="tissue" placeholder="All tissues" clearable
            ><el-option
              v-for="t in ['Skeletal muscle', 'Heart', 'Adipose', 'Liver', 'Cartilage', 'Hypothalamus']"
              :key="t"
              :label="t"
              :value="t"
          /></el-select>
        </div>
        <div>
          <label>Enhancer ID</label
          ><el-input v-model="keyword" placeholder="PERE000001" />
        </div>
        <div>
          <label>Chromosome</label
          ><el-select v-model="chr" placeholder="All chromosomes"
            ><el-option
              v-for="n in 18"
              :key="n"
              :label="`chr${n}`"
              :value="`chr${n}`"
          /></el-select>
        </div>
        <div>
          <label>Annotation Type</label
          ><el-checkbox-group
            ><el-checkbox label="CpG" /><el-checkbox label="SNP" /><el-checkbox
              label="TE" /><el-checkbox label="TFBS"
          /></el-checkbox-group>
        </div>
        <div><label>SNP Identifier</label><el-input placeholder="rsMock..." /></div>
        <div>
          <label>Super-enhancer</label
          ><el-switch v-model="superOnly" active-text="Only" />
        </div>
        <div>
          <label>Confidence Range</label
          ><el-slider range :model-value="[75, 100]" /></div
      ></FilterPanel>
      <div class="content-stack">
        <DataTable :rows="filtered"
          ><template #toolbar
            ><div class="toolbar">
              <SearchBar
                v-model="keyword"
                button-text="Search Annotations"
                placeholder="Enhancer ID, SNP identifier, or annotation keyword"
              /></div></template
          ><el-table-column prop="enh_id" label="Enhancer ID" min-width="125"
            ><template #default="s"
              ><button class="id-link" @click="selected = s.row">
                {{ s.row.enh_id }}
              </button></template
            ></el-table-column
          ><el-table-column
            prop="tissue"
            label="Tissue"
            width="85"
          /><el-table-column prop="cpg_count" label="CpG Sites" width="92"
            ><template #default="s"
              ><span class="count">{{ s.row.cpg_count }}</span></template
            ></el-table-column
          ><el-table-column prop="snp_count" label="SNPs" width="80"
            ><template #default="s"
              ><span class="count">{{ s.row.snp_count }}</span></template
            ></el-table-column
          ><el-table-column
            prop="te_type"
            label="Transposable Element"
            width="105"
          /><el-table-column
            prop="is_super_enhancer"
            label="Super-enhancer"
            width="110"
            ><template #default="s"
              ><el-tag
                :type="s.row.is_super_enhancer ? 'warning' : 'info'"
                effect="plain"
                size="small"
                >{{ s.row.is_super_enhancer ? "Yes" : "No" }}</el-tag
              ></template
            ></el-table-column
          ><el-table-column
            prop="tfbs_count"
            label="TFBS Count"
            width="85"
          /><el-table-column label="Actions" width="230"
            ><template #default="s"
              ><el-button link type="primary" @click="selected = s.row"
                >Preview</el-button
              ><el-button link @click="genome(s.row)"
                >Genome Locus</el-button
              ><el-button
                link
                @click="
                  $router.push({
                    path: '/detail',
                    query: { type: 'enhancer', id: s.row.enh_id },
                  })
                "
                >Details</el-button
              ></template
            ></el-table-column
          ></DataTable
        >
        <section v-if="selected" class="preview-grid">
          <article class="card preview-card annotation-card">
            <span class="card-num">01</span>
            <h3>CpG / SNP Annotation Preview</h3>
            <strong
              >{{ selected.cpg_count }} <small>CpG sites</small> ·
              {{ selected.snp_count }} <small>SNP loci</small></strong
            >
            <div class="dotline">
              <i
                v-for="n in 18"
                :key="n"
                :class="{ active: n % 4 === 0 || n === 11 }"
              />
            </div>
            <p>Variant and methylation-associated records for {{ selected.enh_id }} in the current release.</p>
          </article>
          <article class="card preview-card annotation-card">
            <span class="card-num">02</span>
            <h3>Transposable Element / Super-enhancer</h3>
            <dl class="data-list">
              <div>
                <dt>Primary TE Type</dt>
                <dd>{{ selected.te_type }}</dd>
              </div>
              <div>
                <dt>Super-enhancer</dt>
                <dd>{{ selected.is_super_enhancer ? "Yes" : "No" }}</dd>
              </div>
              <div>
                <dt>Tissue</dt>
                <dd>{{ selected.tissue }}</dd>
              </div>
            </dl>
          </article>
          <article class="card preview-card annotation-card">
            <span class="card-num">03</span>
            <h3>TFBS Annotation</h3>
            <div class="tfbs-score">
              <strong>{{ selected.tfbs_count }}</strong
              ><span>Predicted binding sites</span>
            </div>
            <p>Candidate factors: PPARG · CEBPA · FOXA1</p>
            <el-progress
              :percentage="Math.round(selected.confidence * 100)"
              :stroke-width="7"
            />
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
    600 12px ui-monospace,
    monospace;
  cursor: pointer;
}
.count {
  display: inline-grid;
  place-items: center;
  min-width: 30px;
  height: 24px;
  border: 1px solid #cfd4d6;
  background: #f7f8f8;
  font:
    12px ui-monospace,
    monospace;
}
.annotation-card {
  position: relative;
  overflow: hidden;
}
.card-num {
  position: absolute;
  right: 16px;
  top: 14px;
  color: #a4acae;
  font:
    10px ui-monospace,
    monospace;
}
.annotation-card > strong {
  font:
    600 19px Georgia,
    serif;
}
.annotation-card small {
  color: #788185;
  font: 11px sans-serif;
}
.dotline {
  height: 28px;
  margin: 16px 0;
  display: flex;
  align-items: center;
  border-top: 1px solid #bfc5c7;
}
.dotline i {
  width: 7px;
  height: 7px;
  margin-right: 7px;
  margin-top: -7px;
  border-radius: 50%;
  background: #c9ced0;
  border: 2px solid white;
  box-shadow: 0 0 0 1px #abb2b5;
}
.dotline i.active {
  background: #385751;
}
.tfbs-score {
  display: flex;
  align-items: baseline;
  gap: 8px;
  margin: 20px 0;
}
.tfbs-score strong {
  font:
    600 40px Georgia,
    serif;
}
.tfbs-score span {
  color: #727c80;
  font-size: 11px;
}
</style>
