import request from './request'
export const getDownloads = () => request.get('/downloads')
export const downloadDataset = (key: string) => request.get(`/downloads/${key}`, { responseType: 'blob' })
export const getFaqs = () => request.get('/help/faqs')
