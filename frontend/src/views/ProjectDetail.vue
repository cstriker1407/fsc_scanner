<template>
  <Layout>
    <div v-if="project">
      <div class="page-header">
        <div>
          <el-breadcrumb separator="/">
            <el-breadcrumb-item :to="{ path: '/projects' }">{{ t('projects') }}</el-breadcrumb-item>
            <el-breadcrumb-item>{{ project.name }}</el-breadcrumb-item>
          </el-breadcrumb>
          <h1 class="page-title">{{ project.name }}</h1>
          <p class="page-sub" v-if="project.description">{{ project.description }}</p>
        </div>
        <div style="display:flex;gap:8px">
          <el-button :icon="Edit" @click="openEdit">{{ t('edit') }}</el-button>
          <el-button type="primary" :icon="Plus" @click="showAddVersion = true">{{ t('addVersion') }}</el-button>
        </div>
      </div>

      <el-empty v-if="project.versions?.length === 0" :description="t('noVersions')">
        <el-button type="primary" @click="showAddVersion = true">{{ t('addVersion') }}</el-button>
      </el-empty>

      <div class="versions-list" v-else>
        <el-card v-for="v in project.versions" :key="v.id" class="version-card" shadow="hover">
          <div class="version-header">
            <div class="version-name"><el-icon><Collection /></el-icon>{{ v.version_name }}</div>
            <div style="display:flex;gap:8px;align-items:center">
              <span class="scan-counts">
                <el-tag size="small" type="success" v-if="v.code_scan_count">{{ v.code_scan_count }} {{ t('codeScanCount') }}</el-tag>
                <el-tag size="small" type="warning" v-if="v.firmware_scan_count">{{ v.firmware_scan_count }} {{ t('fwScanCount') }}</el-tag>
              </span>
              <el-button size="small" type="primary" @click="$router.push(`/versions/${v.id}`)">{{ t('open') }}</el-button>
              <el-button size="small" type="danger" plain @click="deleteVersion(v)">{{ t('delete') }}</el-button>
            </div>
          </div>
          <div class="version-desc" v-if="v.description">{{ v.description }}</div>
          <div class="version-date">{{ t('createdAt') }}: {{ formatDate(v.created_at) }}</div>
        </el-card>
      </div>

      <!-- Add Version Dialog -->
      <el-dialog v-model="showAddVersion" :title="t('addVersion')" width="480px">
        <el-form :model="vForm" label-width="100px">
          <el-form-item :label="t('versionName')" required>
            <el-input v-model="vForm.version_name" placeholder="e.g. v1.2.3 / 2024-Q1" />
          </el-form-item>
          <el-form-item :label="t('description')">
            <el-input v-model="vForm.description" type="textarea" :rows="2" />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="showAddVersion = false">{{ t('cancel') }}</el-button>
          <el-button type="primary" @click="addVersion">{{ t('create') }}</el-button>
        </template>
      </el-dialog>

      <!-- Edit Project Dialog -->
      <el-dialog v-model="showEdit" :title="t('editProject')" width="640px">
        <el-form :model="editForm" label-width="160px">
          <el-form-item :label="t('projectName')"><el-input v-model="editForm.name" /></el-form-item>
          <el-form-item :label="t('description')"><el-input v-model="editForm.description" type="textarea" :rows="2" /></el-form-item>
          <el-divider>{{ t('misraRuleset') }}</el-divider>
          <el-form-item :label="t('misraRuleset')">
            <el-select v-model="editForm.misra_ruleset_id" clearable style="width:100%">
              <el-option v-for="r in rulesets" :key="r.id" :label="r.name" :value="r.id" />
            </el-select>
          </el-form-item>
          <el-divider>{{ t('toolPresets') }}</el-divider>
          <el-form-item :label="t('cppcheckPreset')">
            <el-select v-model="editForm.cppcheck_preset_id" clearable style="width:100%">
              <el-option v-for="p in presetsByTool.cppcheck" :key="p.id" :label="p.name" :value="p.id" />
            </el-select>
          </el-form-item>
          <el-form-item :label="t('binwalkPreset')">
            <el-select v-model="editForm.binwalk_preset_id" clearable style="width:100%">
              <el-option v-for="p in presetsByTool.binwalk" :key="p.id" :label="p.name" :value="p.id" />
            </el-select>
          </el-form-item>
          <el-form-item :label="t('firmwalkerPreset')">
            <el-select v-model="editForm.firmwalker_preset_id" clearable style="width:100%">
              <el-option v-for="p in presetsByTool.firmwalker" :key="p.id" :label="p.name" :value="p.id" />
            </el-select>
          </el-form-item>
          <el-form-item :label="t('flawfinderPreset')">
            <el-select v-model="editForm.flawfinder_preset_id" clearable style="width:100%">
              <el-option v-for="p in presetsByTool.flawfinder" :key="p.id" :label="p.name" :value="p.id" />
            </el-select>
          </el-form-item>
          <el-form-item :label="t('detectSecretsPreset')">
            <el-select v-model="editForm.detect_secrets_preset_id" clearable style="width:100%">
              <el-option v-for="p in presetsByTool.detect_secrets" :key="p.id" :label="p.name" :value="p.id" />
            </el-select>
          </el-form-item>
          <el-form-item :label="t('checksecPreset')">
            <el-select v-model="editForm.checksec_preset_id" clearable style="width:100%">
              <el-option v-for="p in presetsByTool.checksec" :key="p.id" :label="p.name" :value="p.id" />
            </el-select>
          </el-form-item>
          <el-form-item :label="t('trufflehogPreset')">
            <el-select v-model="editForm.trufflehog_preset_id" clearable style="width:100%">
              <el-option v-for="p in presetsByTool.trufflehog" :key="p.id" :label="p.name" :value="p.id" />
            </el-select>
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="showEdit = false">{{ t('cancel') }}</el-button>
          <el-button type="primary" :loading="saving" @click="saveEdit">{{ t('save') }}</el-button>
        </template>
      </el-dialog>
    </div>
    <el-skeleton v-else :rows="5" animated />
  </Layout>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Edit, Collection } from '@element-plus/icons-vue'
import Layout from '../components/Layout.vue'
import { projectsApi, versionsApi, rulesetsApi, presetsApi } from '../api/index.js'
import { useI18n } from '../i18n.js'

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const project = ref(null)
const rulesets = ref([])
const presets = ref([])
const showAddVersion = ref(false)
const showEdit = ref(false)
const saving = ref(false)
const vForm = reactive({ version_name: '', description: '' })
const editForm = reactive({
  name: '', description: '', misra_ruleset_id: null,
  cppcheck_preset_id: null, binwalk_preset_id: null, firmwalker_preset_id: null,
  flawfinder_preset_id: null, detect_secrets_preset_id: null,
  checksec_preset_id: null, trufflehog_preset_id: null,
})

const presetsByTool = computed(() => {
  const r = {}
  for (const p of presets.value) {
    if (!r[p.tool_type]) r[p.tool_type] = []
    r[p.tool_type].push(p)
  }
  return r
})

const formatDate = d => d ? new Date(d).toLocaleDateString() : ''

const load = async () => {
  const [pr, rs, ps] = await Promise.all([
    projectsApi.get(route.params.id),
    rulesetsApi.list(),
    presetsApi.list(),
  ])
  project.value = pr.data
  rulesets.value = rs.data
  presets.value = ps.data
}

const openEdit = () => {
  const p = project.value
  Object.assign(editForm, {
    name: p.name, description: p.description,
    misra_ruleset_id: p.misra_ruleset_id,
    cppcheck_preset_id: p.cppcheck_preset_id,
    binwalk_preset_id: p.binwalk_preset_id,
    firmwalker_preset_id: p.firmwalker_preset_id,
    flawfinder_preset_id: p.flawfinder_preset_id,
    detect_secrets_preset_id: p.detect_secrets_preset_id,
    checksec_preset_id: p.checksec_preset_id,
    trufflehog_preset_id: p.trufflehog_preset_id,
  })
  showEdit.value = true
}

const addVersion = async () => {
  if (!vForm.version_name.trim()) { ElMessage.warning(t('versionName') + ' required'); return }
  await versionsApi.create(route.params.id, vForm)
  ElMessage.success(t('versionCreated'))
  showAddVersion.value = false
  Object.assign(vForm, { version_name: '', description: '' })
  await load()
}

const deleteVersion = async (v) => {
  await ElMessageBox.confirm(t('confirmDeleteVersion'), t('confirm'), { type: 'warning' })
  await versionsApi.delete(v.id)
  ElMessage.success(t('versionDeleted'))
  await load()
}

const saveEdit = async () => {
  saving.value = true
  try {
    await projectsApi.update(route.params.id, editForm)
    ElMessage.success(t('projectUpdated'))
    showEdit.value = false
    await load()
  } finally { saving.value = false }
}

onMounted(load)
</script>

<style scoped>
.page-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 24px; }
.page-title { font-size: 22px; font-weight: 700; color: #1a1f2e; margin: 8px 0 4px; }
.page-sub { font-size: 14px; color: #666; }
.versions-list { display: flex; flex-direction: column; gap: 12px; }
.version-header { display: flex; justify-content: space-between; align-items: center; }
.version-name { font-size: 16px; font-weight: 600; color: #1a237e; display: flex; align-items: center; gap: 8px; }
.version-desc { font-size: 13px; color: #666; margin-top: 8px; }
.version-date { font-size: 12px; color: #999; margin-top: 6px; }
.scan-counts { display: flex; gap: 6px; }
</style>
