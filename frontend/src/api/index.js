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
    // 后端 401: 先 throw 给上层 catch 显示错误, 延迟 redirect 给用户看清
    let bodyMsg = '登录已过期, 即将跳回登录页'
    try {
      const ct = resp.headers.get('Content-Type') || ''
      if (ct.includes('application/json')) {
        const d = await resp.json()
        bodyMsg = d.error || d.message || bodyMsg
      }
    } catch { /* ignore */ }
    // Sprint 2: 大屏 tab 不跳登录 (新开 tab, 主 tab 会处理), 仅锁屏
    if (window.location.pathname.startsWith('/overview-screen')) {
      if (typeof window.__nfBigScreenLock === 'function') {
        window.__nfBigScreenLock()
      }
      const err = new Error(bodyMsg)
      err.status = 401
      throw err
    }
    setTimeout(() => {
      localStorage.removeItem('netflex_token')
      localStorage.removeItem('netflex_user')
      window.location.href = '/login'
    }, 2500)
    const err = new Error(bodyMsg)
    err.status = 401
    throw err
  }

  // 204 No Content / 205 Reset: 无 body, 成功直接 return null
  if (resp.status === 204 || resp.status === 205) {
    if (!resp.ok) {
      const err = new Error('请求失败 (' + resp.status + ')')
      err.status = resp.status
      throw err
    }
    return null
  }

  // 其他状态: 最容错 — JSON 先, 再 text fallback (防 abort 返 HTML 错误页)
  const ct = resp.headers.get('Content-Type') || ''
  let data
  if (ct.includes('application/json')) {
    try { data = await resp.json() } catch { data = {} }
  } else {
    const text = await resp.text().catch(() => '')
    data = { error: text || ('请求失败 (' + resp.status + ')'), _raw: text }
  }
  if (!resp.ok) {
    const err = new Error(data.error || data.message || '请求失败')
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
