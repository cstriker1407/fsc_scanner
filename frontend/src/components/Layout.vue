<template>
  <el-container class="app-layout">
    <el-aside width="220px" class="sidebar">
      <div class="logo">
        <span class="logo-icon">🔐</span>
        <div class="logo-info" @click="router.push('/about')" style="cursor:pointer">
          <span class="logo-text">FSC Scanner</span>
          <span class="logo-version">v1.0.7</span>
        </div>
        <button class="lang-btn" @click="toggleLang" :title="lang === 'zh' ? 'Switch to English' : '切换中文'">
          {{ lang === 'zh' ? 'EN' : '中' }}
        </button>
      </div>
      <el-menu :default-active="activeMenu" router background-color="#1a1f2e" text-color="#a8b0c8" active-text-color="#6eb3ff">
        <el-menu-item index="/projects">
          <el-icon><Folder /></el-icon><span>{{ t('projectList') }}</span>
        </el-menu-item>
        <el-menu-item index="/config/presets">
          <el-icon><Setting /></el-icon><span>{{ t('toolPresets') }}</span>
        </el-menu-item>
        <el-menu-item index="/about">
          <el-icon><InfoFilled /></el-icon><span>{{ t('about') }}</span>
        </el-menu-item>
      </el-menu>
      <div class="sidebar-footer">{{ t('tagline') }}</div>
    </el-aside>
    <el-container>
      <el-main class="main-content">
        <slot />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Folder, Setting, InfoFilled } from '@element-plus/icons-vue'
import { useI18n } from '../i18n.js'

const route = useRoute()
const router = useRouter()
const { t, lang } = useI18n()

const activeMenu = computed(() => {
  if (route.path.startsWith('/projects')) return '/projects'
  if (route.path.startsWith('/versions')) return '/projects'
  if (route.path.startsWith('/about')) return '/about'
  return route.path
})

function toggleLang() {
  lang.value = lang.value === 'zh' ? 'en' : 'zh'
}
</script>

<style scoped>
.app-layout { height: 100vh; }
.sidebar { background: #1a1f2e; display: flex; flex-direction: column; }
.logo { padding: 14px 20px; display: flex; align-items: center; gap: 8px; }
.logo-icon { font-size: 22px; }
.logo-info { display: flex; flex-direction: column; flex: 1; gap: 1px; }
.logo-text { font-size: 15px; font-weight: 700; color: #e8eaf6; letter-spacing: 0.5px; line-height: 1.2; }
.logo-version { font-size: 10px; color: #4a5274; font-family: monospace; letter-spacing: 0.5px; }
.lang-btn {
  background: #2d3348; border: 1px solid #3d4568; color: #a8b0c8;
  border-radius: 4px; padding: 2px 7px; font-size: 11px; font-weight: 600;
  cursor: pointer; transition: all 0.15s;
}
.lang-btn:hover { background: #3d4568; color: #e8eaf6; }
.menu-group-title { padding: 8px 20px 4px; font-size: 10px; font-weight: 700; color: #4a5274; text-transform: uppercase; letter-spacing: 1px; }
.sidebar-footer { margin-top: auto; padding: 16px 20px; font-size: 11px; color: #3a4060; border-top: 1px solid #2d3348; }
.main-content { background: #f5f7fa; padding: 24px; overflow-y: auto; }
</style>

<style>
html, body, #app { margin: 0; padding: 0; height: 100%; }
* { box-sizing: border-box; }
</style>
