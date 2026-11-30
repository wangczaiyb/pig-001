import request from './request'

export const getProfile = () => request.get('/profile/me')
export const updateProfile = (data: Record<string, unknown>) => request.put('/profile/me', data)
export const changePassword = (old_password: string, new_password: string, confirm_password: string) =>
  request.put('/profile/change-password', { old_password, new_password, confirm_password })
