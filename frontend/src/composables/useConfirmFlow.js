import { ref } from 'vue'

// Reusable NfConfirm driver. Despite the historical name "useDeleteFlow"
// in the conventions doc, the flow is generic: open a confirmation dialog
// targeting a row, then run an async action on confirm.
//
// Usage:
//   const { visible, target, buildMessage, open, onConfirm } = useConfirmFlow({
//     title: '确认删除',
//     confirmText: '删除',
//     message: (item) => `确定删除「${item.name}」？`,
//     action: async (item) => { await api.delete(`/api/x/${item.id}`); refresh() },
//   })
//
//   <NfConfirm v-model:visible="visible" :title="title" :confirm-text="confirmText"
//              :message="buildMessage()" @confirm="onConfirm" />
export function useConfirmFlow({ title = '确认操作', confirmText = '确定', message, action } = {}) {
  const visible = ref(false)
  const target = ref(null)
  const pending = ref(false)

  function open(item) {
    target.value = item
    visible.value = true
  }

  function buildMessage() {
    if (!target.value) return ''
    if (typeof message === 'function') return message(target.value)
    return message || ''
  }

  async function onConfirm() {
    if (!target.value || pending.value) return
    pending.value = true
    try {
      await action?.(target.value)
    } finally {
      pending.value = false
      target.value = null
    }
  }

  return { visible, target, pending, title, confirmText, buildMessage, open, onConfirm }
}

// Backwards-compatible alias so conventions doc's "useDeleteFlow" reference
// still resolves.
export { useConfirmFlow as useDeleteFlow }
