<template>
  <el-tag :type="tagType" :effect="status === 'running' ? 'light' : 'plain'" size="small">
    <el-icon v-if="status === 'running'" class="is-loading"><Loading /></el-icon>
    {{ label }}
  </el-tag>
</template>
<script setup>
import { computed } from 'vue'
const props = defineProps({ status: String })
const tagType = computed(() => ({
  pending: 'info', running: 'warning', done: 'success', failed: 'danger'
}[props.status] || 'info'))
const label = computed(() => ({
  pending: 'Pending', running: 'Running...', done: 'Done', failed: 'Failed'
}[props.status] || props.status))
</script>
