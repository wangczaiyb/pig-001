import request from './request'
export const getEnhancers = (params?: Record<string, unknown>) => request.get('/enhancers', { params })
export const getEnhancer = (id: string) => request.get(`/enhancers/${id}`)
export const getStatistics = () => request.get('/statistics')
