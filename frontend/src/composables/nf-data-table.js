// H.7+ v4: 全局表格 directive — 双态架构 (锁定 / 解锁) + auto-wrap + resize + tooltip + 持久化
//
// 用法:
//   <table v-data-table="'devices-whitelist'">  <!-- key 启用持久化 -->
//   <table v-data-table>                        <!-- 不传 key 不持久化 -->
//   <table v-data-table.no-resize>              <!-- 关闭 resize -->
//   <table v-data-table.no-tip>                 <!-- 关闭 tip -->
//   <table v-data-table.no-wrap>                <!-- 关闭自动包 .nf-table-wrap -->
//
// 锁定态 (初始): table-layout: fixed + width: 100%, 单元格 ellipsis 截断, 无横向滚动条
// 解锁态 (首拖): 快照所有 th 当前 px 宽 → 加 .nf-unlocked → 切 auto-layout, 拖谁谁变, 兄弟不动

const RESIZER_CLASS = 'nf-col-resizer'
const STATE_KEY = '__nfDataTable'
const LS_PREFIX = 'nf-table-cols/'
const WRAP_CLASS = 'nf-table-wrap'
const UNLOCK_CLASS = 'nf-unlocked'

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
  if (el.parentElement && el.parentElement.classList.contains(WRAP_CLASS)) return
  const wrap = document.createElement('div')
  wrap.className = WRAP_CLASS
  el.parentNode.insertBefore(wrap, el)
  wrap.appendChild(el)
  state.autoWrap = wrap
}

// 把表格从锁定态切到解锁态: 快照所有 th 的当前实际渲染宽度成 px 内联宽
// 之后 table-layout: auto 接管, 拖某列只影响该列, 总宽自然增长 → 容器出滚动条
function unlockTable(table) {
  if (table.classList.contains(UNLOCK_CLASS)) return
  const ths = table.querySelectorAll('thead th')
  let total = 0
  ths.forEach((th) => {
    if (!th.style.width) {
      const w = Math.max(40, Math.round(th.getBoundingClientRect().width))
      th.style.width = w + 'px'
    }
    total += parseInt(th.style.width, 10) || 0
  })
  // 显式 inline table 宽 = ∑列宽, 绕开 width:auto 的 shrink-to-fit 行为
  // 这样兄弟列不会被压缩, 拖宽某列总宽自然增长 → 容器出滚动条
  table.style.width = total + 'px'
  table.classList.add(UNLOCK_CLASS)
  const wrap = table.parentElement
  if (wrap && wrap.classList.contains(WRAP_CLASS)) {
    wrap.classList.add('nf-wrap-unlocked')
  }
}

// 重算 table 总宽 (拖完一列后调) — 保证总宽 = ∑th, 兄弟列纹丝不动
function syncTableWidth(table) {
  let total = 0
  table.querySelectorAll('thead th').forEach((t) => {
    total += parseInt(t.style.width, 10) || 0
  })
  if (total > 0) table.style.width = total + 'px'
}

function startResize(e, th, table, state) {
  e.preventDefault(); e.stopPropagation()
  unlockTable(table)                           // ← 首次拖之前快照所有 th 宽度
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
    syncTableWidth(table)              // ← 重算 table 总宽, 保证兄弟列不被挤压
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
  let applied = false
  table.querySelectorAll('thead th').forEach((th) => {
    const label = thLabel(th)
    if (map[label]) {
      th.style.width = map[label] + 'px'
      th.style.minWidth = map[label] + 'px'
      applied = true
    }
  })
  if (applied) {
    unlockTable(table)
    syncTableWidth(table)                       // ← 持久化恢复后同步 table 总宽
  }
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
