<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '服务工单' }, { label: '内容字典' }]" />
    </template>

    <!-- 工单类别 -->
    <div class="wo-card">
      <div class="wo-card-h">
        <span>工单类别</span>
        <div class="wo-card-spacer"></div>
        <button class="ctrl ctrl-primary sm" @click="addCategory">+ 新增类别</button>
      </div>
      <div class="wo-card-b">
        <table class="wo-tbl">
          <thead>
            <tr><th style="width:22%">名称</th><th style="width:18%">图标</th><th style="width:12%">颜色</th><th style="width:10%">排序</th><th style="width:10%">启用</th><th style="width:16%">操作</th></tr>
          </thead>
          <tbody>
            <tr v-for="c in categories" :key="c.id">
              <td><input class="ctrl sm" v-model="c.name" /></td>
              <td><input class="ctrl sm" v-model="c.icon" placeholder="lucide 名" /></td>
              <td><input class="wo-color" type="color" v-model="c.color" /></td>
              <td><input class="ctrl sm wo-num-input" type="number" v-model.number="c.sort_order" /></td>
              <td><label class="wo-switch"><input type="checkbox" v-model="c.enabled" /><span></span></label></td>
              <td>
                <div class="wo-ops">
                  <button class="ctrl sm" @click="saveCategory(c)">保存</button>
                  <button class="ctrl sm ctrl-danger" @click="delCategory(c.id)">删除</button>
                </div>
              </td>
            </tr>
            <tr v-if="!categories.length"><td colspan="6" class="wo-empty">暂无类别，点右上「新增类别」。</td></tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- 内容模板 -->
    <div class="wo-card">
      <div class="wo-card-h">
        <span>内容模板</span>
        <div class="wo-card-spacer"></div>
        <button class="ctrl ctrl-primary sm" @click="addTemplate">+ 新增模板</button>
      </div>
      <div class="wo-card-b">
        <table class="wo-tbl">
          <thead>
            <tr><th style="width:20%">标题</th><th style="width:16%">所属类别</th><th style="width:34%">内容</th><th style="width:8%">排序</th><th style="width:8%">启用</th><th style="width:14%">操作</th></tr>
          </thead>
          <tbody>
            <tr v-for="t in templates" :key="t.id">
              <td><input class="ctrl sm" v-model="t.title" /></td>
              <td>
                <select class="ctrl sm" v-model="t.category_id">
                  <option :value="null">—</option>
                  <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option>
                </select>
              </td>
              <td><textarea class="wo-ta" v-model="t.content" rows="2"></textarea></td>
              <td><input class="ctrl sm wo-num-input" type="number" v-model.number="t.sort_order" /></td>
              <td><label class="wo-switch"><input type="checkbox" v-model="t.enabled" /><span></span></label></td>
              <td>
                <div class="wo-ops">
                  <button class="ctrl sm" @click="saveTemplate(t)">保存</button>
                  <button class="ctrl sm ctrl-danger" @click="delTemplate(t.id)">删除</button>
                </div>
              </td>
            </tr>
            <tr v-if="!templates.length"><td colspan="6" class="wo-empty">暂无模板，点右上「新增模板」。</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  </PageLayout>
</template>

<script setup>
import './wo-skin.css'
import { ref, onMounted } from 'vue'
import PageLayout from '../../components/PageLayout.vue'
import NfBreadcrumb from '../../components/NfBreadcrumb.vue'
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
/* 页面专属布局(仅排版，颜色全走 tokens / wo-skin) */
.wo-card-spacer { flex: 1; }
.wo-ops { display: flex; gap: 6px; }
.wo-num-input { width: 64px; }
.wo-color { width: 40px; height: 30px; padding: 0; border: 1px solid var(--border); border-radius: var(--ctrl-radius, 6px); background: var(--white); cursor: pointer; }

/* 启用开关 — 用 tokens 配色 */
.wo-switch { display: inline-flex; cursor: pointer; }
.wo-switch input { display: none; }
.wo-switch span { width: 36px; height: 20px; border-radius: 10px; background: var(--border); position: relative; transition: background .15s; }
.wo-switch span::after { content: ''; position: absolute; top: 2px; left: 2px; width: 16px; height: 16px; border-radius: 50%; background: var(--white); transition: transform .15s; }
.wo-switch input:checked + span { background: var(--success); }
.wo-switch input:checked + span::after { transform: translateX(16px); }
</style>
