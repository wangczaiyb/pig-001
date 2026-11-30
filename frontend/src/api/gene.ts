import request from './request'
export const getGenes = (params?: Record<string, unknown>) => request.get('/genes', { params })
export const getGene = (id: string) => request.get(`/genes/${id}`)
