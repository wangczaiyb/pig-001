<script setup lang="ts">
const isDemo = import.meta.env.VITE_DEMO_MODE === 'true'
</script>

<template>
  <div v-if="isDemo" class="demo-notice" role="status">
    Demo environment · Synthetic example data · Changes reset after sleep or restart. Use sample data only.
  </div>
  <router-view />
</template>

<style>
.demo-notice {
  padding: 9px 16px;
  background: #fff4ce;
  color: #614600;
  text-align: center;
  font-size: 13px;
  line-height: 1.5;
}
</style>
