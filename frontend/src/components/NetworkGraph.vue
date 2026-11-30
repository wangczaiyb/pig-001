<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import cytoscape from 'cytoscape'
import type { NetworkEdgeData, NetworkNodeData } from '../types'
const props = defineProps<{ nodes: NetworkNodeData[]; edges: NetworkEdgeData[] }>()
const emit = defineEmits<{ select: [data: NetworkNodeData | NetworkEdgeData, kind: 'node' | 'edge'] }>()
const container = ref<HTMLElement | null>(null)
let cy: cytoscape.Core | null = null
const colors: Record<string, string> = { TF:'#1f3238', eRNA:'#527068', Enhancer:'#8b6d44', Gene:'#475c75', Transcript:'#777b80', SNP:'#87605d' }

function build() {
  if (!container.value) return
  cy?.destroy()
  cy = cytoscape({
    container: container.value,
    elements: [...props.nodes.map(data => ({ data })), ...props.edges.map(data => ({ data }))],
    layout: { name: 'cose', animate: false, padding: 28 },
    style: [
      { selector:'node', style:{ 'label':'data(label)','background-color': ele => colors[ele.data('type')] || '#555','color':'#1c2427','font-size':10,'text-valign':'bottom','text-margin-y':7,'width':28,'height':28,'border-width':2,'border-color':'#fff','text-outline-color':'#fff','text-outline-width':2 } },
      { selector:'edge', style:{ 'width':1.5,'line-color':'#aeb5b8','target-arrow-color':'#aeb5b8','target-arrow-shape':'triangle','curve-style':'bezier','arrow-scale':.7 } },
      { selector:'.dim', style:{ 'opacity':.13 } },
      { selector:'.focus', style:{ 'border-width':4,'border-color':'#cfb276','width':36,'height':36,'z-index':10 } }
    ]
  })
  cy.on('tap','node', evt => { const node = evt.target; cy?.elements().addClass('dim'); node.removeClass('dim').addClass('focus'); node.neighborhood().removeClass('dim'); emit('select', node.data() as NetworkNodeData, 'node') })
  cy.on('tap','edge', evt => emit('select', evt.target.data() as NetworkEdgeData, 'edge'))
}
function reset(){ cy?.elements().removeClass('dim focus'); cy?.fit(undefined, 30) }
function highlight(){ const node = cy?.nodes()[0]; if(node){ cy?.elements().addClass('dim'); node.removeClass('dim').addClass('focus'); node.neighborhood().removeClass('dim') } }
function exportImage(){ if(!cy)return; const a=document.createElement('a');a.href=cy.png({full:true,scale:2,bg:'#ffffff'});a.download='pig-enhancer-network.png';a.click() }
defineExpose({ reset, highlight, exportImage, rebuild: build })
onMounted(build); watch(() => [props.nodes, props.edges], build, { deep:true }); onBeforeUnmount(() => cy?.destroy())
</script>
<template><div ref="container" class="network-canvas" /></template>
<style scoped>.network-canvas{height:500px;background:#fbfcfc;background-image:radial-gradient(#d8dddf 1px,transparent 1px);background-size:20px 20px}</style>
