import request from './request'
export const getNetwork = (params?: Record<string, unknown>) => request.get('/network', { params })
