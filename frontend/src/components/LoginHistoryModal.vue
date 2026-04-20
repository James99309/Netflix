<template>
  <Teleport to="body">
    <Transition name="history">
      <div class="history-mask" v-if="visible" @click.self="close" @keydown.esc="close" tabindex="-1">
        <div class="history-dialog">
          <div class="history-header">
            <div>
              <h3 class="history-title">登录历史</h3>
              <p class="history-sub">{{ userName || '用户' }} 最近 20 条登录记录</p>
            </div>
            <button class="btn-icon" @click="close"><X :size="18" /></button>
          </div>

          <div class="history-body">
            <div v-if="loading" class="history-empty">加载中...</div>
            <div v-else-if="error" class="history-empty error">{{ error }}</div>
            <div v-else-if="!items.length" class="history-empty">暂无登录记录</div>
            <table v-else class="history-table">
              <thead>
                <tr>
                  <th>时间</th>
                  <th>类型</th>
                  <th>IP 地址</th>
                  <th>平台</th>
                  <th>客户端</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="row in items" :key="row.id">
                  <td class="font-num">{{ formatTime(row.created_at) }}</td>
                  <td>
                    <span class="type-badge" :class="row.type">
                      {{ row.type === 'logout' ? '退出' : '登录' }}
                    </span>
                  </td>
                  <td class="font-num">{{ row.ip || '-' }}</td>
                  <td>{{ row.platform || '-' }}</td>
                  <td class="td-client" :title="row.client">{{ row.client || '-' }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, watch } from 'vue'
import { X } from 'lucide-vue-next'
import { api } from '../api'

const props = defineProps({
  visible: { type: Boolean, default: false },
  userId: { type: [Number, String], default: null },
  userName: { type: String, default: '' },
})
const emit = defineEmits(['update:visible'])

const items = ref([])
const loading = ref(false)
const error = ref('')

function close() { emit('update:visible', false) }

async function fetchLogs() {
  if (!props.userId) return
  loading.value = true
  error.value = ''
  try {
    const data = await api.get(`/api/login-logs?user_id=${props.userId}&page_size=20`)
    items.value = data.items || []
  } catch (e) {
    error.value = e.message || '加载失败'
    items.value = []
  } finally {
    loading.value = false
  }
}

function formatTime(iso) {
  if (!iso) return '-'
  try { return new Date(iso).toLocaleString('zh-CN') } catch { return iso }
}

watch(() => props.visible, (v) => {
  if (v) fetchLogs()
})
</script>

<style scoped>
.history-mask {
  position: fixed; inset: 0;
  background: rgba(0, 0, 0, 0.3); backdrop-filter: blur(4px);
  display: flex; align-items: center; justify-content: center;
  z-index: 600;
}
.history-dialog {
  background: var(--white);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-dropdown);
  width: 760px; max-width: 92vw; max-height: 80vh;
  display: flex; flex-direction: column;
}
.history-header {
  display: flex; justify-content: space-between; align-items: flex-start;
  padding: 20px 24px; border-bottom: 1px solid var(--border-light);
}
.history-title { font-size: 17px; font-weight: 600; }
.history-sub { font-size: 13px; color: var(--text-3); margin-top: 4px; }

.history-body { padding: 0; overflow-y: auto; flex: 1; }
.history-empty { padding: 60px; text-align: center; color: var(--text-3); }
.history-empty.error { color: var(--danger); }

.btn-icon {
  width: 32px; height: 32px; border: none;
  border-radius: var(--radius-sm); background: transparent;
  color: var(--text-3); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  transition: all var(--duration) var(--ease);
}
.btn-icon:hover { background: var(--surface); color: var(--text); }

.history-table { width: 100%; border-collapse: collapse; }
.history-table th {
  text-align: left; padding: 12px 16px;
  font-size: 12px; font-weight: 500;
  color: var(--text-3); background: var(--surface);
  border-bottom: 1px solid var(--border-light);
  position: sticky; top: 0; z-index: 1;
}
.history-table td {
  padding: 12px 16px; font-size: 13px;
  border-bottom: 1px solid var(--border-light);
}
.history-table tr:last-child td { border-bottom: none; }
.td-client {
  max-width: 240px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  color: var(--text-3);
}
.font-num { font-family: var(--font-num); }

.type-badge {
  display: inline-block; padding: 2px 10px;
  border-radius: 20px; font-size: 12px; font-weight: 500;
}
.type-badge.login { background: var(--success-bg); color: var(--success); }
.type-badge.logout { background: var(--border-light); color: var(--text-3); }

.history-enter-active { transition: all 0.2s var(--ease); }
.history-leave-active { transition: all 0.15s var(--ease); }
.history-enter-from, .history-leave-to { opacity: 0; }
.history-enter-from .history-dialog { transform: scale(0.96); }
.history-leave-to .history-dialog { transform: scale(0.96); }
</style>
