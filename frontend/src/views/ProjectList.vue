<template>
  <Layout>
    <div class="page-header">
      <div>
        <h1 class="page-title">{{ t('projects') }}</h1>
        <p class="page-sub">{{ t('manageProjectsDesc') }}</p>
      </div>
      <el-button type="primary" :icon="Plus" @click="showCreate = true">{{ t('newProject') }}</el-button>
    </div>

    <!-- Workflow guide shown when no projects exist -->
    <div v-if="!loading && projects.length === 0" class="guide-wrap">

      <!-- Step flow -->
      <div class="guide-header">
        <div class="guide-title-text">
          {{ lang==='zh' ? '快速开始' : 'Quick Start' }}
        </div>
        <p class="guide-subtitle">
          {{ lang==='zh'
            ? '按照以下流程完成您的第一次安全扫描'
            : 'Follow these steps to complete your first security scan' }}
        </p>
      </div>

      <div class="steps-row">
        <div v-for="(step, i) in guideSteps" :key="i" class="step-wrap">
          <div class="step-card">
            <div class="step-num" :style="{ background: step.color }">{{ i + 1 }}</div>
            <div class="step-icon">{{ step.icon }}</div>
            <div class="step-title">{{ lang==='zh' ? step.zh.title : step.en.title }}</div>
            <div class="step-desc">{{ lang==='zh' ? step.zh.desc : step.en.desc }}</div>
          </div>
          <div v-if="i < guideSteps.length - 1" class="step-arrow">›</div>
        </div>
      </div>

      <!-- Scan type breakdown -->
      <div class="scan-types">
        <div class="scan-type-card">
          <div class="scan-type-icon">📝</div>
          <div class="scan-type-title">{{ lang==='zh' ? '代码扫描' : 'Code Scan' }}</div>
          <div class="scan-type-desc">{{ lang==='zh' ? '上传 .zip / .c / .h / .cpp 源文件' : 'Upload .zip / .c / .h / .cpp source files' }}</div>
          <div class="tool-tags">
            <span class="tool-tag misra">cppcheck + MISRA</span>
            <span class="tool-tag flaw">flawfinder</span>
            <span class="tool-tag secret">detect-secrets</span>
          </div>
        </div>
        <div class="scan-type-sep">{{ lang==='zh' ? '或' : 'or' }}</div>
        <div class="scan-type-card">
          <div class="scan-type-icon">💾</div>
          <div class="scan-type-title">{{ lang==='zh' ? '固件扫描' : 'Firmware Scan' }}</div>
          <div class="scan-type-desc">{{ lang==='zh' ? '上传 .bin / .elf / .hex / .srec 固件文件' : 'Upload .bin / .elf / .hex / .srec firmware files' }}</div>
          <div class="tool-tags">
            <span class="tool-tag binwalk">binwalk</span>
            <span class="tool-tag walker">firmwalker</span>
            <span class="tool-tag checksec">checksec</span>
            <span class="tool-tag truffle">trufflehog</span>
          </div>
        </div>
      </div>

      <div style="text-align:center;margin-top:28px">
        <el-button type="primary" size="large" :icon="Plus" @click="showCreate = true">
          {{ lang==='zh' ? '新建第一个项目' : 'Create Your First Project' }}
        </el-button>
      </div>
    </div>

    <div class="project-grid" v-else>
      <el-card v-for="p in projects" :key="p.id" class="project-card" shadow="hover" @click="$router.push(`/projects/${p.id}`)">
        <div class="project-name">
          {{ p.name }}
          <el-button class="delete-btn" size="small" type="danger" plain :icon="Delete"
            @click.stop="deleteProject(p)" />
        </div>
        <div class="project-desc">{{ p.description || t('noDescription') }}</div>
        <div class="project-meta">
          <span><el-icon><FolderOpened /></el-icon> {{ p.version_count || 0 }} {{ t('versions') }}</span>
          <span class="project-date">{{ formatDate(p.created_at) }}</span>
        </div>
        <div class="project-ruleset" v-if="p.misra_ruleset_name">
          <el-tag size="small" type="info">{{ p.misra_ruleset_name }}</el-tag>
        </div>
      </el-card>
    </div>

    <el-dialog v-model="showCreate" :title="t('createProject')" width="600px" @closed="resetForm">
      <el-form :model="form" label-width="160px" ref="formRef">
        <el-form-item :label="t('projectName')" required>
          <el-input v-model="form.name" placeholder="e.g. ECU Gateway v2" />
        </el-form-item>
        <el-form-item :label="t('description')">
          <el-input v-model="form.description" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item :label="t('misraRuleset')">
          <el-select v-model="form.misra_ruleset_id" clearable style="width:100%">
            <el-option v-for="r in rulesets" :key="r.id" :label="r.name" :value="r.id" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('cppcheckPreset')">
          <el-select v-model="form.cppcheck_preset_id" clearable style="width:100%">
            <el-option v-for="p in presetsByTool.cppcheck" :key="p.id" :label="p.name" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('binwalkPreset')">
          <el-select v-model="form.binwalk_preset_id" clearable style="width:100%">
            <el-option v-for="p in presetsByTool.binwalk" :key="p.id" :label="p.name" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('firmwalkerPreset')">
          <el-select v-model="form.firmwalker_preset_id" clearable style="width:100%">
            <el-option v-for="p in presetsByTool.firmwalker" :key="p.id" :label="p.name" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('flawfinderPreset')">
          <el-select v-model="form.flawfinder_preset_id" clearable style="width:100%">
            <el-option v-for="p in presetsByTool.flawfinder" :key="p.id" :label="p.name" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('detectSecretsPreset')">
          <el-select v-model="form.detect_secrets_preset_id" clearable style="width:100%">
            <el-option v-for="p in presetsByTool.detect_secrets" :key="p.id" :label="p.name" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('checksecPreset')">
          <el-select v-model="form.checksec_preset_id" clearable style="width:100%">
            <el-option v-for="p in presetsByTool.checksec" :key="p.id" :label="p.name" :value="p.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreate = false">{{ t('cancel') }}</el-button>
        <el-button type="primary" :loading="saving" @click="createProject">{{ t('create') }}</el-button>
      </template>
    </el-dialog>
  </Layout>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Plus, Delete } from '@element-plus/icons-vue'
import Layout from '../components/Layout.vue'
import { projectsApi, rulesetsApi, presetsApi } from '../api/index.js'
import { ElMessageBox } from 'element-plus'
import { useI18n } from '../i18n.js'

const { t, lang } = useI18n()

const guideSteps = [
  {
    icon: '🏗️', color: '#3949ab',
    zh: { title: '新建项目', desc: '填写项目名称和描述，选择工具预设（可保持默认）' },
    en: { title: 'Create Project', desc: 'Set project name, description and tool presets (defaults work fine)' },
  },
  {
    icon: '📋', color: '#00897b',
    zh: { title: '添加版本', desc: '为项目添加软件版本，如 v1.2.3 或 2025-Q2' },
    en: { title: 'Add Version', desc: 'Add a version tag to the project, e.g. v1.2.3 or 2025-Q2' },
  },
  {
    icon: '📁', color: '#f57c00',
    zh: { title: '上传文件', desc: '上传源代码压缩包 / 源文件，或固件二进制文件（支持多文件）' },
    en: { title: 'Upload Files', desc: 'Upload source code archives / files, or firmware binaries (multi-file supported)' },
  },
  {
    icon: '▶️', color: '#c62828',
    zh: { title: '开始扫描', desc: '点击代码扫描、固件扫描，或使用"全部扫描"并发执行' },
    en: { title: 'Start Scan', desc: 'Click Code Scan, Firmware Scan, or use Scan All for concurrent execution' },
  },
  {
    icon: '📊', color: '#6a1b9a',
    zh: { title: '查看报告', desc: '扫描完成后查看 HTML 安全报告，按工具 / 严重性过滤分析结果' },
    en: { title: 'View Report', desc: 'Review the HTML security report; filter findings by tool or severity' },
  },
]
const router = useRouter()
const projects = ref([])
const rulesets = ref([])
const presets = ref([])
const loading = ref(false)
const showCreate = ref(false)
const saving = ref(false)
const form = reactive({ name: '', description: '', misra_ruleset_id: null, cppcheck_preset_id: null, binwalk_preset_id: null, firmwalker_preset_id: null, flawfinder_preset_id: null, detect_secrets_preset_id: null, checksec_preset_id: null, trufflehog_preset_id: null })

const presetsByTool = computed(() => {
  const r = {}
  for (const p of presets.value) {
    if (!r[p.tool_type]) r[p.tool_type] = []
    r[p.tool_type].push(p)
  }
  return r
})

const formatDate = d => d ? new Date(d).toLocaleDateString() : ''

const resetForm = () => Object.assign(form, { name: '', description: '', misra_ruleset_id: null, cppcheck_preset_id: null, binwalk_preset_id: null, firmwalker_preset_id: null, flawfinder_preset_id: null, detect_secrets_preset_id: null, checksec_preset_id: null, trufflehog_preset_id: null })

const load = async () => {
  loading.value = true
  try {
    const [pr, rs, ps] = await Promise.all([projectsApi.list(), rulesetsApi.list(), presetsApi.list()])
    projects.value = pr.data
    rulesets.value = rs.data
    presets.value = ps.data
    const defaults = {}
    for (const p of ps.data) { if (p.is_default && !defaults[p.tool_type]) defaults[p.tool_type] = p.id }
    if (!form.cppcheck_preset_id) form.cppcheck_preset_id = defaults.cppcheck || null
    if (!form.binwalk_preset_id) form.binwalk_preset_id = defaults.binwalk || null
    if (!form.firmwalker_preset_id) form.firmwalker_preset_id = defaults.firmwalker || null
    if (!form.flawfinder_preset_id) form.flawfinder_preset_id = defaults.flawfinder || null
    if (!form.detect_secrets_preset_id) form.detect_secrets_preset_id = defaults.detect_secrets || null
    if (!form.checksec_preset_id) form.checksec_preset_id = defaults.checksec || null
    if (rulesets.value.length > 0 && !form.misra_ruleset_id) { const def = rulesets.value.find(r => r.is_default); form.misra_ruleset_id = def?.id || rulesets.value[0]?.id }
  } finally { loading.value = false }
}

const deleteProject = async (p) => {
  await ElMessageBox.confirm(t('confirmDeleteProject'), t('confirm'), { type: 'warning' })
  await projectsApi.delete(p.id)
  ElMessage.success(t('projectDeleted'))
  await load()
}

const createProject = async () => {
  if (!form.name.trim()) { ElMessage.warning(t('projectName') + ' required'); return }
  saving.value = true
  try {
    const { data } = await projectsApi.create(form)
    ElMessage.success('Project created')
    showCreate.value = false
    router.push(`/projects/${data.id}`)
  } finally { saving.value = false }
}

onMounted(load)
</script>

<style scoped>
.page-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 24px; }
.page-title { font-size: 22px; font-weight: 700; color: #1a1f2e; margin: 0; }
.page-sub { font-size: 14px; color: #666; margin-top: 4px; }
.project-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 16px; }
.project-card { cursor: pointer; transition: transform 0.15s; }
.project-card:hover { transform: translateY(-2px); }
.project-name { font-size: 16px; font-weight: 600; color: #1a237e; margin-bottom: 6px; display: flex; justify-content: space-between; align-items: center; }
.delete-btn { opacity: 0; transition: opacity 0.15s; }
.project-card:hover .delete-btn { opacity: 1; }
.project-desc { font-size: 13px; color: #666; margin-bottom: 12px; min-height: 38px; }
.project-meta { display: flex; justify-content: space-between; font-size: 12px; color: #999; }
.project-meta span { display: flex; align-items: center; gap: 4px; }
.project-date { }
.project-ruleset { margin-top: 10px; }

/* ── Workflow guide ───────────────────────────────────────────── */
.guide-wrap { padding: 8px 0 24px; }

.guide-header { text-align: center; margin-bottom: 32px; }
.guide-title-text { font-size: 20px; font-weight: 700; color: #1a237e; margin-bottom: 8px; }
.guide-subtitle { font-size: 14px; color: #888; margin: 0; }

/* Steps row */
.steps-row { display: flex; align-items: flex-start; justify-content: center; gap: 0; margin-bottom: 36px; flex-wrap: wrap; }
.step-wrap { display: flex; align-items: center; gap: 0; }
.step-card {
  width: 158px; background: #fff; border: 1px solid #e8eaf6; border-radius: 10px;
  padding: 18px 12px 16px; text-align: center; position: relative;
  box-shadow: 0 2px 8px rgba(26,35,126,0.06); transition: box-shadow 0.15s, transform 0.15s;
}
.step-card:hover { box-shadow: 0 4px 16px rgba(26,35,126,0.12); transform: translateY(-2px); }
.step-num {
  width: 24px; height: 24px; border-radius: 50%; color: #fff;
  font-size: 12px; font-weight: 800; display: flex; align-items: center; justify-content: center;
  position: absolute; top: -10px; left: 50%; transform: translateX(-50%);
}
.step-icon { font-size: 28px; margin-bottom: 8px; line-height: 1; }
.step-title { font-size: 13px; font-weight: 700; color: #1a237e; margin-bottom: 6px; }
.step-desc { font-size: 11px; color: #888; line-height: 1.6; }
.step-arrow { font-size: 28px; color: #c5cae9; padding: 0 4px; margin-top: -16px; user-select: none; }

/* Scan type cards */
.scan-types { display: flex; align-items: center; justify-content: center; gap: 16px; flex-wrap: wrap; }
.scan-type-card {
  flex: 1; max-width: 400px; min-width: 260px;
  background: #fff; border: 1px solid #e8eaf6; border-radius: 10px;
  padding: 20px 24px; box-shadow: 0 2px 8px rgba(26,35,126,0.05);
}
.scan-type-sep { font-size: 18px; color: #bbb; font-weight: 600; padding: 0 8px; }
.scan-type-icon { font-size: 28px; margin-bottom: 8px; }
.scan-type-title { font-size: 15px; font-weight: 700; color: #1a237e; margin-bottom: 6px; }
.scan-type-desc { font-size: 12px; color: #888; margin-bottom: 12px; }
.tool-tags { display: flex; flex-wrap: wrap; gap: 6px; }
.tool-tag { font-size: 11px; padding: 2px 8px; border-radius: 4px; font-family: monospace; font-weight: 600; }
.tool-tag.misra   { background: #fce4ec; color: #c2185b; }
.tool-tag.flaw    { background: #e0f7fa; color: #00838f; }
.tool-tag.secret  { background: #ede7f6; color: #6a1b9a; }
.tool-tag.binwalk { background: #e8f5e9; color: #2e7d32; }
.tool-tag.walker  { background: #fff3e0; color: #e65100; }
.tool-tag.checksec{ background: #e3f2fd; color: #1565c0; }
.tool-tag.truffle { background: #fbe9e7; color: #bf360c; }
</style>
