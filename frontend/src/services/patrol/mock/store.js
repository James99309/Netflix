// src/services/patrol/mock/store.js
// 巡更 mock 数据持久层：localStorage 命名空间 nf_patrol_*，首访注入 seed。
import { seed } from './seed'

const NS = 'nf_patrol_'
const COLLECTIONS = ['checkpoints', 'routes', 'plans', 'tasks', 'records', 'exceptions']
const SETTINGS_KEY = NS + 'settings'
const SEEDED_FLAG = NS + 'seeded_v1'

function read(name) {
  try { return JSON.parse(localStorage.getItem(NS + name) || '[]') }
  catch { return [] }
}
function write(name, arr) { localStorage.setItem(NS + name, JSON.stringify(arr)) }

export function ensureSeeded() {
  if (localStorage.getItem(SEEDED_FLAG)) return
  COLLECTIONS.forEach(c => write(c, seed[c] || []))
  localStorage.setItem(SETTINGS_KEY, JSON.stringify(seed.settings || {}))
  localStorage.setItem(SEEDED_FLAG, '1')
}

export function resetAll() {
  COLLECTIONS.forEach(c => localStorage.removeItem(NS + c))
  localStorage.removeItem(SETTINGS_KEY)
  localStorage.removeItem(SEEDED_FLAG)
  ensureSeeded()
}

let _seq = Date.now()
function nextId(prefix) { return `${prefix}_${(_seq++).toString(36)}` }

export const store = {
  list(name) { ensureSeeded(); return read(name) },
  get(name, id) { return read(name).find(x => x.id === id) || null },
  create(name, obj) {
    ensureSeeded()
    const arr = read(name)
    const row = { ...obj, id: obj.id || nextId(name.slice(0, 2)), created_at: new Date().toISOString() }
    arr.unshift(row); write(name, arr); return row
  },
  update(name, id, patch) {
    const arr = read(name); const i = arr.findIndex(x => x.id === id)
    if (i < 0) return null
    arr[i] = { ...arr[i], ...patch }; write(name, arr); return arr[i]
  },
  remove(name, id) {
    const arr = read(name).filter(x => x.id !== id); write(name, arr); return true
  },
  getSettings() { ensureSeeded(); try { return JSON.parse(localStorage.getItem(SETTINGS_KEY) || '{}') } catch { return {} } },
  saveSettings(s) { localStorage.setItem(SETTINGS_KEY, JSON.stringify(s)); return s },
}
