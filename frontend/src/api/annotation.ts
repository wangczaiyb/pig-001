import request from './request'
export const getAnnotations = (params?: Record<string, unknown>) => request.get('/annotations', { params })
