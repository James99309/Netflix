// H.7+ v3: 全局表格 directive — auto-wrap + resize + tooltip + localStorage 持久化
//
// 用法:
//   <table v-data-table="'devices-whitelist'">  <!-- key 启用持久化 -->
//   <table v-data-table>                        <!-- 不传 key 不持久化 -->
//   <table v-data-table.no-resize>              <!-- 关闭 resize -->
//   <table v-data-table.no-tip>                 <!-- 关闭 tip -->
//   <table v-data-table.no-wrap>                <!-- 关闭自动包 .nf-table-wrap -->
//
// 自动 wrap: directive mounted 时检测 parent 是否已有 .nf-table-wrap, 没有自动包一层
// → 模板层 0 改动获得三层规范结构 (.nf-table-wrap > table)

const RESIZER_CLASS = 'nf-col-resizer'
const STATE_KEY = '__nfDataTable'
const LS_PREFIX = 'nf-table-cols/'
const WRAP_CLASS = 'nf-table-wrap'

function loadWidths(key) {
  if (!key) return null
  try {
    const raw = localStorage.getItem(LS_PREFIX + key)
    return raw ? JSON.parse(raw) : null
  } catch { return null }
}
function saveWidths(key, map) {
  if (!key) return
  try { localStorage.setItem(LS_PREFIX + key, JSON.stringify(map)) } catch {}
}

function thLabel(th) {
  return th.dataset.colKey || th.textContent.trim().slice(0, 32) || '_'
}

function autoWrap(el, state) {
  // 已经在 .nf-table-wrap 内, 跳过
  if (el.parentElement && el.parentElement.classList.contains(WRAP_CLASS)) return
  const wrap = document.createElement('div')
  wrap.className = WRAP_CLASS
  el.parentNode.insertBefore(wrap, el)
  wrap.appendChild(el)
  state.autoWrap = wrap
}

function startResize(e, th, table, state) {
  e.preventDefault(); e.stopPropagation()
  const startX = e.pageX
  const startW = th.offsetWidth

  document.body.style.cursor = 'col-resize'
  document.body.style.userSelect = 'none'
  th.classList.add('resizing')

  function onMove(ev) {
    const dx = ev.pageX - startX
    const newW = Math.max(40, startW + dx)
    th.style.width = newW + 'px'
    th.style.minWidth = newW + 'px'
  }
  function onUp() {
    document.removeEventListener('mousemove', onMove)
    document.removeEventListener('mouseup', onUp)
    document.body.style.cursor = ''
    document.body.style.userSelect = ''
    th.classList.remove('resizing')
    if (state.key) {
      const map = {}
      table.querySelectorAll('thead th').forEach((t) => {
        if (t.style.width) map[thLabel(t)] = parseInt(t.style.width, 10)
      })
      saveWidths(state.key, map)
    }
  }
  document.addEventListener('mousemove', onMove)
  document.addEventListener('mouseup', onUp)
}

function applyStoredWidths(table, key) {
  const map = loadWidths(key)
  if (!map) return
  table.querySelectorAll('thead th').forEach((th) => {
    const label = thLabel(th)
    if (map[label]) {
      th.style.width = map[label] + 'px'
      th.style.minWidth = map[label] + 'px'
    }
  })
}

function injectResizers(table, state) {
  const ths = table.querySelectorAll('thead th')
  ths.forEach((th) => {
    if (th.querySelector('.' + RESIZER_CLASS)) return
    if (th.offsetWidth > 0 && th.offsetWidth < 50) return
    const handle = document.createElement('div')
    handle.className = RESIZER_CLASS
    handle.addEventListener('mousedown', (e) => startResize(e, th, table, state))
    handle.addEventListener('click', (e) => e.stopPropagation())
    const cs = getComputedStyle(th)
    if (cs.position === 'static') th.style.position = 'relative'
    th.appendChild(handle)
  })
}

function tipHandler(e) {
  const td = e.target.closest('td, th')
  if (!td) return
  let target = td
  const child = td.firstElementChild
  if (child && child.scrollWidth > child.clientWidth + 1) {
    target = child
  }
  if (target.scrollWidth > target.clientWidth + 1) {
    if (!td.title) td.title = td.textContent.trim()
  } else if (td.title) {
    td.removeAttribute('title')
  }
}

function init(el, binding) {
  if (el[STATE_KEY]) return
  const modifiers = binding.modifiers || {}
  const key = typeof binding.value === 'string' ? binding.value : null
  const state = { modifiers, key }
  el[STATE_KEY] = state

  // 自动包 .nf-table-wrap
  if (!modifiers.noWrap) {
    autoWrap(el, state)
  }

  if (!modifiers.noResize) {
    requestAnimationFrame(() => {
      applyStoredWidths(el, key)
      injectResizers(el, state)
    })
    try {
      const obs = new MutationObserver(() => {
        applyStoredWidths(el, key)
        injectResizers(el, state)
      })
      obs.observe(el, { childList: true, subtree: true })
      state.observer = obs
    } catch {}
  }

  if (!modifiers.noTip) {
    el.addEventListener('mouseover', tipHandler)
    state.tipHandler = tipHandler
  }
}

function teardown(el) {
  const st = el[STATE_KEY]
  if (!st) return
  if (st.observer) st.observer.disconnect()
  if (st.tipHandler) el.removeEventListener('mouseover', st.tipHandler)
  // 解 wrap (如果是自动加的)
  if (st.autoWrap && st.autoWrap.parentNode) {
    const wrap = st.autoWrap
    wrap.parentNode.insertBefore(el, wrap)
    wrap.remove()
  }
  el[STATE_KEY] = null
}

export const vDataTable = {
  mounted(el, binding) { init(el, binding) },
  updated(el, binding) {
    if (!el[STATE_KEY]) init(el, binding)
    else if (!(binding.modifiers || {}).noResize) {
      const st = el[STATE_KEY]
      requestAnimationFrame(() => injectResizers(el, st))
    }
  },
  unmounted(el) { teardown(el) },
}

export default vDataTable
