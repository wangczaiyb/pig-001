import request from './request'

export const getUsers = (params?: Record<string, unknown>) => request.get('/users', { params })
export const createUser = (data: Record<string, unknown>) => request.post('/users', data)
export const updateUser = (id: number, data: Record<string, unknown>) => request.put(`/users/${id}`, data)
export const resetPassword = (id: number, new_password: string) => request.put(`/users/${id}/reset-password`, { new_password })
export const updateStatus = (id: number, status: string) => request.put(`/users/${id}/status`, { status })
export const deleteUser = (id: number) => request.delete(`/users/${id}`)
export const getLoginLogs = (params?: Record<string, unknown>) => request.get('/users/login-logs', { params })
export const getOperationLogs = (params?: Record<string, unknown>) => request.get('/users/operation-logs', { params })
