import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
})

export const getLoginUrl = () => api.get('/auth/login').then(r => r.data.url)
export const getMe = (userId: string) => api.get(`/auth/me/${userId}`).then(r => r.data)
export const triggerSync = (userId: string) => api.post(`/videos/sync/${userId}`).then(r => r.data)
export const getVideos = (userId: string) => api.get(`/videos/${userId}`).then(r => r.data)
export const updateTags = (videoId: string, tags: object) => api.put(`/videos/${videoId}/tags`, tags).then(r => r.data)
export const getContentDna = (userId: string, days = 90) => api.get(`/analytics/${userId}/content-dna?days=${days}`).then(r => r.data)
export const getGrowthStory = (userId: string, days = 90) => api.get(`/analytics/${userId}/growth-story?days=${days}`).then(r => r.data)
export const getSummary = (userId: string, days = 90) => api.get(`/analytics/${userId}/summary?days=${days}`).then(r => r.data)
