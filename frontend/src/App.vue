<template>
  <el-config-provider>
    <router-view />
  </el-config-provider>
</template>

<script setup>
import { ref, provide } from 'vue'
import { LANG_KEY } from './i18n.js'

const lang = ref('zh')
provide(LANG_KEY, lang)
</script>
