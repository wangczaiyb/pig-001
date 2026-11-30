<script setup lang="ts">
defineProps<{ rows: any[]; total?: number }>()
</script>
<template>
  <div class="table-wrap card">
    <slot name="toolbar" />
    <el-table :data="rows" style="width:100%" border><slot /></el-table>
    <div class="table-footer"><span>{{ total ?? rows.length }} records</span><el-pagination background layout="prev, pager, next" :total="total ?? rows.length" :page-size="10" /></div>
  </div>
</template>
<style scoped>.table-wrap{overflow:hidden}</style>
