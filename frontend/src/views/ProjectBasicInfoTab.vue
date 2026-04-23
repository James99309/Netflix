<!--
  项目信息 / 基本信息 Tab
  - 本地单项目: 从 /api/projects 取第一个项目, PUT /api/projects/:id 保存
  - 三方单位直接以文本录入 (单位名+联系人+电话+邮箱), 不再走字典
  - 地图首次加载以浏览器位置为中心, 经纬度只读, marker 可拖动修正
-->
<template>
  <div class="basic-tab">
    <div v-if="loading" class="muted center" style="padding:40px">加载中…</div>
    <div v-else-if="!project" class="muted center" style="padding:40px">
      尚未初始化项目 — 请先完成系统初始化
    </div>

    <template v-else>
      <!-- 项目身份徽章 (单行紧凑): 接入标识 + 云平台连接状态 + 复制 + 提示尾巴 -->
      <div class="identity-row" v-if="project.code">
        <div class="identity-banner" :title="'云平台接入标识, 创建后不可修改'">
          <ShieldCheck :size="12" class="identity-icon" />
          <span class="identity-label">云平台接入标识</span>
          <span class="identity-code">{{ project.code }}</span>
          <span class="cloud-status" :class="{ connected: cloudConnected }">
            <span class="dot"></span>{{ cloudConnected ? '已接入云平台' : '未接入云平台' }}
          </span>
          <button class="btn-icon-copy" @click="copyCode" :title="copied ? '已复制' : '复制'">
            <component :is="copied ? Check : Copy" :size="12" />
          </button>
        </div>
        <span class="identity-hint">本地部署, 系统只维护一个项目; 基本信息与三方单位变更保存后立即生效。</span>
        <div class="identity-actions">
          <button class="ctrl ctrl-ghost btn-sm" @click="reload" :disabled="saving">重置</button>
          <button class="ctrl ctrl-primary btn-sm" :disabled="saving" @click="save">
            <Save :size="12" /> {{ saving ? '保存中…' : '保存修改' }}
          </button>
        </div>
      </div>

      <div class="layout">
        <!-- 左: 表单 -->
        <section class="panel panel-form">
          <div class="panel-title">项目基本信息</div>
          <div class="form-grid-2">
            <div class="form-row">
              <label>项目名称 <span class="req">*</span></label>
              <input v-model="form.name" class="ctrl ctrl-input" />
            </div>
            <div class="form-row">
              <label>项目类型</label>
              <NfSelect v-model="form.type" :options="typeOptions" placeholder="请选择" />
            </div>
          </div>
          <div class="form-row">
            <label>概况描述</label>
            <textarea v-model="form.description" class="ctrl ctrl-textarea" rows="3"
                      placeholder="项目概况, 建设规模, 服务范围等"></textarea>
          </div>

          <div class="panel-title sub">三方单位</div>
          <div class="unit-block" v-for="col in UNIT_COLUMNS" :key="col.prefix">
            <div class="unit-head">{{ col.label }}</div>
            <div class="form-row">
              <label>单位名称</label>
              <input v-model="form[col.prefix + '_name']" class="ctrl ctrl-input"
                     :placeholder="`请输入${col.label}名称`" />
            </div>
            <div class="unit-contact-grid">
              <div class="form-row">
                <label>联系人</label>
                <input v-model="form[col.prefix + '_leader']" class="ctrl ctrl-input" placeholder="姓名" />
              </div>
              <div class="form-row">
                <label>联系电话</label>
                <input v-model="form[col.prefix + '_phone']" class="ctrl ctrl-input" placeholder="手机 / 固话" />
              </div>
              <div class="form-row">
                <label>邮箱</label>
                <input v-model="form[col.prefix + '_email']" class="ctrl ctrl-input" placeholder="xxx@xxx.com" />
              </div>
            </div>
          </div>

          <div v-if="saveError" class="error-box">{{ saveError }}</div>
        </section>

        <!-- 右: 地址 + 地图 -->
        <section class="panel panel-map">
          <div class="panel-title">项目地址</div>
          <div class="addr-row">
            <input v-model="form.address" class="ctrl ctrl-input"
                   placeholder="输入关键字搜索地址, 如 上海虹桥会展中心"
                   @keyup.enter="searchAddress" />
            <button class="ctrl ctrl-primary" @click="searchAddress" :disabled="mapSearching">
              <Search :size="13" /> {{ mapSearching ? '搜索中…' : '定位' }}
            </button>
          </div>
          <div class="addr-coord">
            <span class="muted sm">经度</span>
            <input :value="form.location?.[0] || ''" class="ctrl ctrl-input readonly-coord"
                   readonly style="max-width:130px" />
            <span class="muted sm">纬度</span>
            <input :value="form.location?.[1] || ''" class="ctrl ctrl-input readonly-coord"
                   readonly style="max-width:130px" />
            <span class="muted sm">点地图定位, 拖标记微调</span>
          </div>

          <div class="panel-title sub">地图位置</div>
          <div ref="mapEl" class="map-canvas"></div>
          <div v-if="searchResults.length" class="panel-title sub">地址检索结果</div>
          <ul v-if="searchResults.length" class="search-results">
            <li v-for="(r, i) in searchResults" :key="i" @click="pickResult(r)">
              <div class="sr-name">{{ r.name }}</div>
              <div class="sr-addr muted sm">{{ r.address || r.district || '' }}</div>
            </li>
          </ul>
        </section>
      </div>
    </template>

    <NfToast v-model:visible="toast.visible" :message="toast.msg" :type="toast.type" />
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import { Search, Save, ShieldCheck, Copy, Check } from 'lucide-vue-next'
import { api } from '../api'
import NfSelect from '../components/NfSelect.vue'
import NfToast from '../components/NfToast.vue'

const loading = ref(true)
const project = ref(null)
const saving = ref(false)
const saveError = ref('')
const copied = ref(false)
let _copyResetTimer = null
const toast = reactive({ visible: false, msg: '', type: 'success' })
function showToast(msg, type = 'success') { toast.msg = msg; toast.type = type; toast.visible = true }

// 云平台接入状态 (MVP: 暂时恒为 false, 待后续北向接口接入真实状态源)
const cloudConnected = ref(false)

async function copyCode() {
  const code = project.value?.code
  if (!code) return
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(code)
    } else {
      const ta = document.createElement('textarea')
      ta.value = code; ta.style.position = 'fixed'; ta.style.opacity = '0'
      document.body.appendChild(ta); ta.select(); document.execCommand('copy')
      document.body.removeChild(ta)
    }
    copied.value = true
    showToast('项目编号已复制')
    clearTimeout(_copyResetTimer)
    _copyResetTimer = setTimeout(() => { copied.value = false }, 1600)
  } catch (err) {
    showToast('复制失败, 请手动选中', 'error')
  }
}

// ── 枚举 ──
const typeOptions = [
  { value: 0, label: '未分类' },
  { value: 1, label: '会展中心' },
  { value: 2, label: '交通枢纽' },
  { value: 3, label: '酒店/商业' },
  { value: 4, label: '文化/展览' },
  { value: 5, label: '工业/园区' },
  { value: 6, label: '市政/民用' },
]

const UNIT_COLUMNS = [
  { prefix: 'construction_unit', label: '建设单位' },
  { prefix: 'engineering_unit',  label: '工程单位' },
  { prefix: 'operating_unit',    label: '运营单位' },
]

const UNIT_FIELD_KEYS = UNIT_COLUMNS.flatMap(c => [
  `${c.prefix}_name`, `${c.prefix}_leader`, `${c.prefix}_phone`, `${c.prefix}_email`,
])

// ── 数据 ──
const form = reactive({
  name: '', type: 0, description: '',
  address: '', location: null,
  ...Object.fromEntries(UNIT_FIELD_KEYS.map(k => [k, ''])),
})

// location 容错: 接受 [lng,lat] 或 [[lng,lat],...] (多边形)
function _coerceLocation(loc) {
  if (!Array.isArray(loc) || loc.length === 0) return null
  const first = loc[0]
  if (Array.isArray(first)) {
    const n = loc.length
    const sum = loc.reduce((acc, p) => [acc[0] + (p[0] || 0), acc[1] + (p[1] || 0)], [0, 0])
    return [sum[0] / n, sum[1] / n]
  }
  return [Number(loc[0]) || 0, Number(loc[1]) || 0]
}

async function reload() {
  loading.value = true
  try {
    const res = await api.get('/api/projects')
    const list = Array.isArray(res) ? res : (res.items || [])
    project.value = list[0] || null
    if (project.value) {
      const p = project.value
      form.name = p.name || ''
      form.type = p.type || 0
      form.description = p.description || ''
      form.address = p.address || ''
      form.location = _coerceLocation(p.location)
      UNIT_FIELD_KEYS.forEach(k => { form[k] = p[k] || '' })
    }
  } catch (e) {
    showToast(e.message || '加载失败', 'error')
  } finally {
    loading.value = false
  }
  // 必须等 loading=false 渲染出 v-else 里的 mapEl, 否则 renderMap 拿不到 DOM
  await nextTick()
  renderMap()
}

async function save() {
  if (!project.value) return
  saveError.value = ''
  saving.value = true
  try {
    const body = {
      name: form.name.trim(),
      type: form.type,
      description: form.description,
      address: form.address,
      location: form.location,
    }
    UNIT_FIELD_KEYS.forEach(k => { body[k] = form[k] })
    await api.put(`/api/projects/${project.value.id}`, body)
    showToast('已保存', 'success')
  } catch (e) {
    saveError.value = e.message || '保存失败'
  } finally {
    saving.value = false
  }
}

// ── 高德地图 ──
const mapEl = ref(null)
let amap = null
let marker = null
const mapSearching = ref(false)
const searchResults = ref([])

const DEFAULT_CENTER = [121.473701, 31.230416]  // 上海人民广场做最终兜底

function _ensureMarker() {
  if (!amap || !form.location) return
  if (!marker) {
    marker = new window.AMap.Marker({
      position: form.location,
      draggable: true,
      map: amap,
      icon: new window.AMap.Icon({
        size: new window.AMap.Size(28, 36),
        image: 'https://webapi.amap.com/theme/v1.3/markers/n/mark_r.png',
        imageSize: new window.AMap.Size(28, 36),
      }),
    })
    marker.on('dragend', (e) => {
      const lnglat = e.lnglat || marker.getPosition()
      const p = [lnglat.getLng(), lnglat.getLat()]
      form.location = p
      _reverseGeocode(p)
    })
  } else {
    marker.setPosition(form.location)
  }
}

function renderMap() {
  if (!mapEl.value) return
  if (!window.AMap) {
    // AMap 脚本还没 ready (理论上 <script> 同步加载不会走到这里, 留个兜底)
    setTimeout(renderMap, 200)
    return
  }
  // 初始化 map. 永远建, 无论是否有 form.location
  if (!amap) {
    amap = new window.AMap.Map(mapEl.value, {
      zoom: form.location ? 15 : 11,
      center: form.location || DEFAULT_CENTER,
      viewMode: '2D',
    })
    // 鼠标点击地图任意位置 → marker 跳到该点 + 反查地址 (与拖 marker 微调互不冲突)
    amap.on('click', (e) => {
      if (!e.lnglat) return
      const p = [e.lnglat.getLng(), e.lnglat.getLat()]
      form.location = p
      _reverseGeocode(p)
    })
    if (form.location) {
      _ensureMarker()
    } else {
      _autoLocate()   // 无坐标 → 异步拿定位再 setCenter (不落 marker)
    }
    return
  }
  // 后续 form.location 变化 (搜索选点或拖动) → 同步 marker + 居中
  if (form.location) {
    _ensureMarker()
    amap.setCenter(form.location)
  } else if (marker) {
    marker.setMap(null); marker = null
  }
}

// 反查地址: 点图选点 / 拖 marker 后, 根据经纬度找最近的详细地址写入 form.address
// 以 AMap.Geocoder.getAddress 的 formattedAddress (最近匹配) 为主, 附近 POI 为备
function _reverseGeocode(lnglat) {
  if (!window.AMap || !lnglat) return
  window.AMap.plugin('AMap.Geocoder', () => {
    try {
      const geocoder = new window.AMap.Geocoder({
        city: '全国',
        extensions: 'all',   // 带上 POI, 方便选"最近的地点"
        radius: 200,
      })
      geocoder.getAddress(lnglat, (status, result) => {
        if (status !== 'complete' || !result.regeocode) return
        const r = result.regeocode
        // 优先取最近 POI 的 name + address 更精准; 其次用 formattedAddress
        let best = ''
        if (Array.isArray(r.pois) && r.pois.length) {
          const nearest = r.pois[0]
          best = [nearest.name, nearest.address].filter(Boolean).join(' ')
        }
        if (!best) best = r.formattedAddress || ''
        if (best) form.address = best
      })
    } catch (e) { /* ignore */ }
  })
}

// 自动定位: 先 HTML5 geolocation (HTTPS 才稳), 失败兜底到高德 IP 定位 (CitySearch)
function _autoLocate() {
  if (!amap || !window.AMap) return
  const done = (lng, lat, zoom = 13) => {
    if (!amap) return
    amap.setCenter([lng, lat])
    amap.setZoom(zoom)
  }
  const fallbackAMapIP = () => {
    window.AMap.plugin('AMap.CitySearch', () => {
      try {
        const cs = new window.AMap.CitySearch()
        cs.getLocalCity((status, result) => {
          if (status === 'complete' && result?.bounds) {
            amap && amap.setBounds(result.bounds)
          }
        })
      } catch (e) { /* ignore */ }
    })
  }
  // HTML5 geolocation 在 HTTP+LAN 下被浏览器禁用, 会直接 PERMISSION_DENIED;
  // 没有这个接口或被拒都落到高德 IP 兜底
  if (!navigator.geolocation) return fallbackAMapIP()
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      const wgs = [pos.coords.longitude, pos.coords.latitude]
      // 浏览器返回 WGS84, 要转成 GCJ02 才能和高德地图对齐
      if (window.AMap.convertFrom) {
        window.AMap.convertFrom(wgs, 'gps', (status, result) => {
          if (status === 'complete' && result.locations?.length) {
            const p = result.locations[0]
            done(p.lng, p.lat, 15)
          } else {
            done(wgs[0], wgs[1], 13)  // 硬用, 偏移 ~500m 可接受
          }
        })
      } else {
        done(wgs[0], wgs[1], 13)
      }
    },
    () => fallbackAMapIP(),
    { timeout: 5000, enableHighAccuracy: false, maximumAge: 60000 }
  )
}

watch(() => form.location, () => renderMap())

async function searchAddress() {
  if (!form.address.trim()) { showToast('请先输入地址', 'error'); return }
  if (!window.AMap) { showToast('高德地图未加载', 'error'); return }
  mapSearching.value = true
  try {
    await new Promise((resolve) => {
      window.AMap.plugin('AMap.PlaceSearch', () => {
        const ps = new window.AMap.PlaceSearch({ city: '全国', pageSize: 8 })
        ps.search(form.address.trim(), (status, result) => {
          if (status === 'complete' && result && result.poiList && result.poiList.pois.length) {
            searchResults.value = result.poiList.pois
            pickResult(result.poiList.pois[0])
          } else {
            searchResults.value = []
            showToast('未找到匹配地址', 'error')
          }
          resolve()
        })
      })
    })
  } finally {
    mapSearching.value = false
  }
}

function pickResult(poi) {
  if (!poi || !poi.location) return
  form.location = [poi.location.lng, poi.location.lat]
  if (poi.address || poi.district || poi.name) {
    const full = (poi.pname || '') + (poi.cityname || '') + (poi.adname || '') + (poi.address || '') + ' ' + poi.name
    if (!form.address || form.address.length < 6) form.address = full.trim()
  }
}

onMounted(reload)
onBeforeUnmount(() => {
  if (amap) { amap.destroy(); amap = null; marker = null }
})
</script>

<style scoped>
.basic-tab { padding: 0; }

/* 项目身份 — 徽章 + 尾巴提示 单行排列 */
.identity-row {
  display: flex; align-items: center; gap: 12px;
  margin-bottom: 10px; flex-wrap: wrap;
}
.identity-banner {
  display: inline-flex; align-items: center; gap: 8px;
  padding: 4px 10px;
  background: rgba(59, 130, 246, 0.08);
  border: 1px solid rgba(59, 130, 246, 0.22);
  border-radius: 14px;
  font-size: 12px; line-height: 1;
  max-width: 100%;
}
.identity-icon { color: var(--accent); flex-shrink: 0; }
.identity-label { color: var(--text-3); flex-shrink: 0; }
.identity-code {
  font-family: 'SF Mono', 'Consolas', 'Menlo', monospace;
  font-size: 12px; font-weight: 600; color: var(--accent);
  letter-spacing: 0.3px; user-select: all;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.cloud-status {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 0 8px; height: 18px;
  border-radius: 9px;
  background: rgba(148, 163, 184, 0.18);
  color: var(--text-3);
  font-size: 11px;
  flex-shrink: 0;
}
.cloud-status.connected { background: rgba(34, 197, 94, 0.16); color: #16a34a; }
.cloud-status .dot {
  width: 6px; height: 6px; border-radius: 50%;
  background: currentColor; opacity: 0.7;
}
.btn-icon-copy {
  display: inline-flex; align-items: center; justify-content: center;
  width: 20px; height: 20px; padding: 0;
  background: transparent; border: none; cursor: pointer;
  color: var(--text-3); border-radius: 4px; flex-shrink: 0;
}
.btn-icon-copy:hover { background: rgba(59, 130, 246, 0.12); color: var(--accent); }
.identity-hint { font-size: 12px; color: var(--text-3); line-height: 1.4; }

/* 顶部操作区: 靠右 */
.identity-actions {
  margin-left: auto;
  display: flex; gap: 8px; align-items: center;
}
.identity-actions .btn-sm {
  height: 28px; padding: 0 12px; font-size: 12px;
  display: inline-flex; align-items: center; gap: 4px;
}

.layout { display: grid; grid-template-columns: 1.1fr 1fr; gap: 16px; }
@media (max-width: 1100px) { .layout { grid-template-columns: 1fr; } }

.panel {
  background: var(--white); border: 1px solid var(--border-light);
  border-radius: var(--radius-md); padding: 16px 18px;
}
.panel-title {
  font-size: 13px; font-weight: 600; color: var(--text-2);
  margin-bottom: 14px; padding-bottom: 8px;
  border-bottom: 1px solid var(--border-light);
}
.panel-title.sub { margin-top: 14px; font-size: 12px; color: var(--text-3); }

.form-grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px 14px; }
.form-row { display: flex; flex-direction: column; gap: 5px; margin-bottom: 12px; }
.form-row label { font-size: 12px; font-weight: 500; color: var(--text-2); }
.req { color: var(--danger); }
.ctrl-input { width: 100%; }
.ctrl-textarea { height: auto; padding: 8px 10px; resize: vertical; width: 100%; min-height: 60px; }
:deep(.nf-select .nf-select-trigger) { height: 32px; }
.readonly-coord {
  background: var(--bg-soft, #f4f6f8);
  color: var(--text-3); cursor: default;
}

/* 三方单位: 每家一块, 单位名占一行, 联系人/电话/邮箱一行 3 列 */
.unit-block {
  border: 1px solid var(--border-light);
  border-radius: var(--radius-sm);
  padding: 10px 12px 2px;
  margin-bottom: 10px;
}
.unit-head {
  font-size: 12px; font-weight: 600; color: var(--text-2);
  margin-bottom: 8px;
}
.unit-contact-grid { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 8px 12px; }

.addr-row { display: grid; grid-template-columns: 1fr auto; gap: 8px; margin-bottom: 10px; }
.addr-coord {
  display: flex; align-items: center; gap: 6px; flex-wrap: wrap;
  margin-bottom: 12px;
}
.addr-coord .sm { font-size: 11px; }

.error-box {
  padding: 8px 12px; margin: 8px 0;
  background: rgba(239, 68, 68, 0.08);
  border: 1px solid rgba(239, 68, 68, 0.3);
  color: #dc2626; border-radius: var(--radius-sm); font-size: 12px;
}

.map-canvas { width: 100%; height: 360px; border-radius: var(--radius-sm); }
.search-results { list-style: none; padding: 0; margin: 0; max-height: 160px; overflow-y: auto; }
.search-results li {
  padding: 6px 8px; cursor: pointer; border-radius: var(--radius-sm);
}
.search-results li:hover { background: var(--accent-bg); }
.sr-name { font-size: 12px; color: var(--text); }
.sr-addr { font-size: 11px; }

.muted { color: var(--text-3); }
.sm { font-size: 11px; }
.center { text-align: center; }
</style>
