import axios from 'axios'
import { ElMessage } from 'element-plus'

const api = axios.create({ baseURL: '/api' })

api.interceptors.response.use(
  r => r,
  err => {
    const msg = err.response?.data?.detail || err.message || 'Request failed'
    ElMessage.error(msg)
    return Promise.reject(err)
  }
)

export const projectsApi = {
  list: () => api.get('/projects'),
  create: d => api.post('/projects', d),
  get: id => api.get(`/projects/${id}`),
  update: (id, d) => api.put(`/projects/${id}`, d),
  delete: id => api.delete(`/projects/${id}`),
}

export const versionsApi = {
  list: pid => api.get(`/projects/${pid}/versions`),
  create: (pid, d) => api.post(`/projects/${pid}/versions`, d),
  get: id => api.get(`/versions/${id}`),
  update: (id, d) => api.put(`/versions/${id}`, d),
  delete: id => api.delete(`/versions/${id}`),
}

export const artifactsApi = {
  // Code — accepts one or more File objects
  uploadCode: (vid, files) => {
    const fd = new FormData()
    const arr = Array.isArray(files) ? files : [files]
    arr.forEach(f => fd.append('files', f))
    return api.post(`/versions/${vid}/code/upload`, fd, { headers: { 'Content-Type': 'multipart/form-data' } })
  },
  deleteAllCode: vid => api.delete(`/versions/${vid}/code`),
  codeTree: vid => api.get(`/versions/${vid}/code/tree`),
  // Firmware — accepts one or more File objects
  uploadFirmware: (vid, files) => {
    const fd = new FormData()
    const arr = Array.isArray(files) ? files : [files]
    arr.forEach(f => fd.append('files', f))
    return api.post(`/versions/${vid}/firmware/upload`, fd, { headers: { 'Content-Type': 'multipart/form-data' } })
  },
  deleteFirmware: artifactId => api.delete(`/artifacts/firmware/${artifactId}`),
  deleteAllFirmware: vid => api.delete(`/versions/${vid}/firmware`),
}

export const codeScansApi = {
  start: artifactId => api.post('/code-scans', { artifact_id: artifactId }),
  get: id => api.get(`/code-scans/${id}`),
  status: id => api.get(`/code-scans/${id}/status`),
  reportUrl: id => `/api/code-scans/${id}/report`,
}

export const firmwareScansApi = {
  start: artifactId => api.post('/firmware-scans', { artifact_id: artifactId }),
  get: id => api.get(`/firmware-scans/${id}`),
  status: id => api.get(`/firmware-scans/${id}/status`),
  reportUrl: id => `/api/firmware-scans/${id}/report`,
}

export const rulesetsApi = {
  list: () => api.get('/rulesets'),
  create: d => api.post('/rulesets', d),
  get: id => api.get(`/rulesets/${id}`),
  update: (id, d) => api.put(`/rulesets/${id}`, d),
  delete: id => api.delete(`/rulesets/${id}`),
  upload: (name, file) => {
    const fd = new FormData(); fd.append('file', file)
    return api.post(`/rulesets/upload?name=${encodeURIComponent(name)}`, fd, { headers: { 'Content-Type': 'multipart/form-data' } })
  },
}

export const presetsApi = {
  list: (toolType) => api.get('/tool-presets', { params: toolType ? { tool_type: toolType } : {} }),
  create: d => api.post('/tool-presets', d),
  get: id => api.get(`/tool-presets/${id}`),
  update: (id, d) => api.put(`/tool-presets/${id}`, d),
  delete: id => api.delete(`/tool-presets/${id}`),
}
