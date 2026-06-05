<template>
  <div class="wo-dict">
    <header class="wo-dict__head">
      <div>
        <h2>内容字典</h2>
        <p class="wo-dict__sub">维护工单类别与预设内容模板，派单时可直接选用。</p>
      </div>
    </header>

    <!-- 工单类别 -->
    <section class="wo-card">
      <div class="wo-card__head">
        <h3>工单类别</h3>
        <button class="wo-btn wo-btn--primary" @click="addCategory">+ 新增类别</button>
      </div>
      <table class="wo-table">
        <thead>
          <tr><th style="width:22%">名称</th><th style="width:18%">图标</th><th style="width:12%">颜色</th><th style="width:10%">排序</th><th style="width:10%">启用</th><th style="width:16%">操作</th></tr>
        </thead>
        <tbody>
          <tr v-for="c in categories" :key="c.id">
            <td><input class="wo-input" v-model="c.name" /></td>
            <td><input class="wo-input" v-model="c.icon" placeholder="lucide 名" /></td>
            <td><input class="wo-color" type="color" v-model="c.color" /></td>
            <td><input class="wo-input wo-input--num" type="number" v-model.number="c.sort_order" /></td>
            <td><label class="wo-switch"><input type="checkbox" v-model="c.enabled" /><span></span></label></td>
            <td class="wo-ops">
              <button class="wo-btn" @click="saveCategory(c)">保存</button>
              <button class="wo-btn wo-btn--danger" @click="delCategory(c.id)">删除</button>
            </td>
          </tr>
          <tr v-if="!categories.length"><td colspan="6" class="wo-empty">暂无类别，点右上「新增类别」。</td></tr>
        </tbody>
      </table>
    </section>

    <!-- 内容模板 -->
    <section class="wo-card">
      <div class="wo-card__head">
        <h3>内容模板</h3>
        <button class="wo-btn wo-btn--primary" @click="addTemplate">+ 新增模板</button>
      </div>
      <table class="wo-table">
        <thead>
          <tr><th style="width:20%">标题</th><th style="width:16%">所属类别</th><th style="width:34%">内容</th><th style="width:8%">排序</th><th style="width:8%">启用</th><th style="width:14%">操作</th></tr>
        </thead>
        <tbody>
          <tr v-for="t in templates" :key="t.id">
            <td><input class="wo-input" v-model="t.title" /></td>
            <td>
              <select class="wo-input" v-model="t.category_id">
                <option :value="null">—</option>
                <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option>
              </select>
            </td>
            <td><textarea class="wo-input wo-textarea" v-model="t.content" rows="2"></textarea></td>
            <td><input class="wo-input wo-input--num" type="number" v-model.number="t.sort_order" /></td>
            <td><label class="wo-switch"><input type="checkbox" v-model="t.enabled" /><span></span></label></td>
            <td class="wo-ops">
              <button class="wo-btn" @click="saveTemplate(t)">保存</button>
              <button class="wo-btn wo-btn--danger" @click="delTemplate(t.id)">删除</button>
            </td>
          </tr>
          <tr v-if="!templates.length"><td colspan="6" class="wo-empty">暂无模板，点右上「新增模板」。</td></tr>
        </tbody>
      </table>
    </section>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import {
  listCategories, upsertCategory, removeCategory,
  listTemplates, upsertTemplate, removeTemplate,
} from './mock/workOrdersMock'
import { seedDictionaryOnce } from './mock/seed'

const categories = ref([])
const templates = ref([])

function reload() {
  categories.value = listCategories()
  templates.value = listTemplates()
}
function addCategory() {
  upsertCategory({ name: '新类别', icon: 'Tag', color: '#06b6d4', sort_order: categories.value.length + 1, enabled: true })
  reload()
}
function saveCategory(c) { upsertCategory({ ...c }); reload() }
function delCategory(id) { removeCategory(id); reload() }
function addTemplate() {
  upsertTemplate({ category_id: null, title: '新模板', content: '', sort_order: templates.value.length + 1, enabled: true })
  reload()
}
function saveTemplate(t) { upsertTemplate({ ...t }); reload() }
function delTemplate(id) { removeTemplate(id); reload() }

onMounted(() => { seedDictionaryOnce(); reload() })
</script>

<style scoped>
.wo-dict { padding: 24px 28px; color: var(--text-primary, #e2e8f0); }
.wo-dict__head { margin-bottom: 18px; }
.wo-dict__head h2 { margin: 0 0 4px; font-size: 20px; }
.wo-dict__sub { margin: 0; color: var(--text-secondary, #94a3b8); font-size: 13px; }

.wo-card { background: var(--card-bg, #1e293b); border: 1px solid var(--border-color, #334155); border-radius: 12px; padding: 16px 18px; margin-bottom: 20px; }
.wo-card__head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
.wo-card__head h3 { margin: 0; font-size: 15px; }

.wo-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.wo-table th { text-align: left; color: var(--text-secondary, #94a3b8); font-weight: 500; padding: 8px 10px; border-bottom: 1px solid var(--border-color, #334155); }
.wo-table td { padding: 7px 10px; border-bottom: 1px solid var(--border-color-soft, #2a3a4f); vertical-align: middle; }
.wo-empty { text-align: center; color: var(--text-secondary, #94a3b8); padding: 18px 0; }

.wo-input { width: 100%; box-sizing: border-box; background: var(--input-bg, #0f172a); border: 1px solid var(--border-color, #334155); color: var(--text-primary, #e2e8f0); border-radius: 6px; padding: 6px 8px; font-size: 13px; }
.wo-input:focus { outline: none; border-color: #06b6d4; }
.wo-input--num { width: 64px; }
.wo-textarea { resize: vertical; font-family: inherit; }
.wo-color { width: 40px; height: 30px; padding: 0; border: 1px solid var(--border-color, #334155); border-radius: 6px; background: transparent; cursor: pointer; }

.wo-ops { display: flex; gap: 6px; }
.wo-btn { background: var(--input-bg, #0f172a); border: 1px solid var(--border-color, #334155); color: var(--text-primary, #e2e8f0); border-radius: 6px; padding: 6px 12px; font-size: 12px; cursor: pointer; transition: all .15s; }
.wo-btn:hover { border-color: #06b6d4; }
.wo-btn--primary { background: #06b6d4; border-color: #06b6d4; color: #0f172a; font-weight: 600; }
.wo-btn--primary:hover { background: #0891b2; }
.wo-btn--danger:hover { border-color: #ef4444; color: #ef4444; }

.wo-switch { display: inline-flex; cursor: pointer; }
.wo-switch input { display: none; }
.wo-switch span { width: 36px; height: 20px; border-radius: 10px; background: var(--border-color, #334155); position: relative; transition: background .15s; }
.wo-switch span::after { content: ''; position: absolute; top: 2px; left: 2px; width: 16px; height: 16px; border-radius: 50%; background: #fff; transition: transform .15s; }
.wo-switch input:checked + span { background: #22c55e; }
.wo-switch input:checked + span::after { transform: translateX(16px); }
</style>
