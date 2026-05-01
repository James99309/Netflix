const BASE = ''

async function request(url, options = {}) {
  const token = localStorage.getItem('netflex_token')
  const headers = { ...options.headers }
  if (token) headers['Authorization'] = `Bearer ${token}`
  if (options.body && !(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json'
  }

  const resp = await fetch(BASE + url, { ...options, headers })

  if (resp.status === 401) {
    localStorage.removeItem('netflex_token')
    localStorage.removeItem('netflex_user')
    window.location.href = '/login'
    throw new Error('未授权')
  }

  const data = await resp.json()
  if (!resp.ok) {
    const err = new Error(data.error || '请求失败')
    err.status = resp.status
    err.data   = data
    throw err
  }
  return data
}

export const api = {
  get:    (url) => request(url),
  post:   (url, body) => request(url, { method: 'POST', body: JSON.stringify(body) }),
  put:    (url, body) => request(url, { method: 'PUT', body: JSON.stringify(body) }),
  delete: (url) => request(url, { method: 'DELETE' }),
  patch:  (url, body) => request(url, { method: 'PATCH', body: JSON.stringify(body) }),
  upload: (url, formData) => request(url, { method: 'POST', body: formData }),
  uploadPut: (url, formData) => request(url, { method: 'PUT', body: formData }),
}

/** Download a binary file (e.g. Excel export). Triggers browser download. */
export async function download(url) {
  const token = localStorage.getItem('netflex_token')
  const resp = await fetch(BASE + url, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  })
  if (!resp.ok) {
    const err = await resp.json().catch(() => ({}))
    throw new Error(err.error || '下载失败')
  }
  const blob = await resp.blob()
  const cd = resp.headers.get('Content-Disposition') || ''
  const match = cd.match(/filename="?(.+?)"?$/i)
  const filename = match ? decodeURIComponent(match[1]) : 'export.xlsx'
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = filename
  a.click()
  URL.revokeObjectURL(a.href)
}
