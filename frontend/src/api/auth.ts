import request from './request'

export const loginApi = (username: string, password: string) =>
  request.post('/auth/login', { username, password })
export const meApi = () => request.get('/auth/me')
export const logoutApi = () => request.post('/auth/logout')
