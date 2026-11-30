<script setup lang="ts">
defineProps<{ title?: string }>()
defineEmits<{ reset: []; apply: [] }>()
</script>
<template>
  <aside class="filter card">
    <div class="filter-title"><div><span>FILTERS</span><h2>{{ title || 'Filter Criteria' }}</h2></div><button @click="$emit('reset')">Reset</button></div>
    <div class="filter-body"><slot /></div>
    <div class="filter-action"><el-button type="primary" plain style="width:100%" @click="$emit('apply')">Apply Filters</el-button></div>
  </aside>
</template>
<style scoped>
.filter { position:sticky;top:98px;overflow:hidden; }
.filter-title { position:relative;padding:18px;display:flex;align-items:center;justify-content:space-between;color:#fff;background:linear-gradient(125deg,#073d2c,#0b5d3d); }
.filter-title::after{content:"";position:absolute;inset:auto 0 0;height:2px;background:linear-gradient(90deg,#c8a45a 0 34%,transparent 34%)}
.filter-title span { color:#8fb6a1;font:8px ui-monospace,monospace;letter-spacing:.15em; }
.filter-title h2 { margin:4px 0 0;font-size:15px; }
.filter-title button { padding:5px 8px;color:#d2e0d9;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.15);border-radius:5px;cursor:pointer;font-size:10px; }
.filter-body { padding:18px;display:grid;gap:16px; }
.filter-body :deep(label) { display:block;margin-bottom:7px;color:#536b60;font-size:11px;font-weight:700; }
.filter-body :deep(.el-select),.filter-body :deep(.el-input) { width:100%; }
.filter-action { padding:0 18px 18px; }
@media(max-width:900px){.filter{position:static}}
</style>
