<template>
  <Layout>
    <div class="page-header">
      <div>
        <h1 class="page-title">{{ t('toolPresets') }}</h1>
        <p class="page-sub">{{ t('configuration') }}</p>
      </div>
      <el-button type="primary" :icon="Plus" @click="openCreate">{{ t('newPreset') }}</el-button>
    </div>

    <!-- cppcheck section first, with embedded MISRA management -->
    <div class="tool-group" v-if="presetsByTool['cppcheck']">
      <div class="tool-group-header">
        <span class="tool-name">cppcheck</span>
        <span class="tool-desc">{{ t('toolDescCppcheck') }}</span>
      </div>
      <el-table :data="presetsByTool['cppcheck']" stripe>
        <el-table-column :label="t('name')" prop="name" width="220">
          <template #default="{ row }">
            {{ row.name }}
            <el-tag v-if="row.is_builtin" size="small" type="info" style="margin-left:6px">{{ t('builtIn') }}</el-tag>
            <el-tag v-if="row.is_default" size="small" type="success" style="margin-left:6px">{{ t('default') }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column :label="t('parameters')" min-width="260">
          <template #default="{ row }"><code class="params">{{ row.parameters || '(none)' }}</code></template>
        </el-table-column>
        <el-table-column :label="t('description')" prop="description" min-width="200" />
        <el-table-column :label="t('actions')" width="160" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="openEdit(row)">{{ t('edit') }}</el-button>
            <el-button size="small" type="danger" plain :disabled="!!row.is_builtin" @click="deletePreset(row)">{{ t('delete') }}</el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- MISRA Ruleset sub-section -->
      <div class="misra-section">
        <div class="misra-header">
          <span class="misra-title">MISRA C 规则集</span>
          <span class="misra-desc">cppcheck-misra 插件使用的规则文本，每行一条规则</span>
          <el-button size="small" type="primary" :icon="Plus" @click="openCreateRuleset">{{ t('newRuleset') }}</el-button>
        </div>
        <el-table :data="rulesets" stripe size="small">
          <el-table-column :label="t('name')" prop="name" width="220">
            <template #default="{ row }">
              {{ row.name }}
              <el-tag v-if="row.is_builtin" size="small" type="info" style="margin-left:6px">{{ t('builtIn') }}</el-tag>
              <el-tag v-if="row.is_default" size="small" type="success" style="margin-left:6px">{{ t('default') }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column :label="t('description')" prop="description" min-width="200" />
          <el-table-column label="规则数" width="90">
            <template #default="{ row }">{{ countRules(row.content) }}</template>
          </el-table-column>
          <el-table-column :label="t('actions')" width="160" fixed="right">
            <template #default="{ row }">
              <el-button size="small" @click="openEditRuleset(row)">{{ t('edit') }}</el-button>
              <el-button size="small" type="danger" plain :disabled="!!row.is_builtin" @click="deleteRuleset(row)">{{ t('delete') }}</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <!-- Other tool groups -->
    <div v-for="toolType in otherToolTypes" :key="toolType" class="tool-group">
      <div class="tool-group-header">
        <span class="tool-name">{{ toolType }}</span>
        <span class="tool-desc">{{ toolDescriptions[toolType] }}</span>
      </div>
      <el-table :data="presetsByTool[toolType] || []" stripe>
        <el-table-column :label="t('name')" prop="name" width="220">
          <template #default="{ row }">
            {{ row.name }}
            <el-tag v-if="row.is_builtin" size="small" type="info" style="margin-left:6px">{{ t('builtIn') }}</el-tag>
            <el-tag v-if="row.is_default" size="small" type="success" style="margin-left:6px">{{ t('default') }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column :label="t('parameters')" min-width="260">
          <template #default="{ row }"><code class="params">{{ row.parameters || '(none)' }}</code></template>
        </el-table-column>
        <el-table-column :label="t('description')" prop="description" min-width="200" />
        <el-table-column :label="t('actions')" width="160" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="openEdit(row)">{{ t('edit') }}</el-button>
            <el-button size="small" type="danger" plain :disabled="!!row.is_builtin" @click="deletePreset(row)">{{ t('delete') }}</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- Preset Dialog -->
    <el-dialog v-model="showDialog" :title="editing ? t('edit') : t('newPreset')" width="560px">
      <el-form :model="form" label-width="120px">
        <el-form-item :label="t('name')" required><el-input v-model="form.name" /></el-form-item>
        <el-form-item :label="t('toolType')" required>
          <el-select v-model="form.tool_type" :disabled="!!editing" style="width:100%">
            <el-option v-for="t2 in allToolTypes" :key="t2" :label="t2" :value="t2" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('parameters')">
          <el-input v-model="form.parameters" placeholder="e.g. --enable=all --std=c99" />
          <div class="param-hint">{{ toolDescriptions[form.tool_type] }}</div>
        </el-form-item>
        <el-form-item :label="t('description')">
          <el-input v-model="form.description" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showDialog = false">{{ t('cancel') }}</el-button>
        <el-button type="primary" :loading="saving" @click="save">{{ t('save') }}</el-button>
      </template>
    </el-dialog>

    <!-- Ruleset Dialog -->
    <el-dialog v-model="showRulesetDialog" :title="editingRuleset ? t('editRuleset') : t('newRuleset')" width="700px">
      <el-form :model="rForm" label-width="120px">
        <el-form-item :label="t('rulesetName')" required><el-input v-model="rForm.name" /></el-form-item>
        <el-form-item :label="t('description')"><el-input v-model="rForm.description" /></el-form-item>
        <el-form-item :label="t('rulesetContent')">
          <el-input v-model="rForm.content" type="textarea" :rows="12" placeholder="Rule 1.1&#10;Description of rule 1.1&#10;Rule 1.2&#10;..." style="font-family:monospace;font-size:12px" />
        </el-form-item>
        <el-form-item label="或上传文件">
          <el-upload :auto-upload="false" :on-change="onRulesetFile" :show-file-list="false" accept=".cfg,.txt">
            <el-button size="small">{{ t('uploadFile') }}</el-button>
          </el-upload>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showRulesetDialog = false">{{ t('cancel') }}</el-button>
        <el-button type="primary" :loading="savingRuleset" @click="saveRuleset">{{ t('save') }}</el-button>
      </template>
    </el-dialog>
  </Layout>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import Layout from '../components/Layout.vue'
import { presetsApi, rulesetsApi } from '../api/index.js'
import { useI18n } from '../i18n.js'

const { t } = useI18n()
const presets = ref([])
const rulesets = ref([])
const showDialog = ref(false)
const showRulesetDialog = ref(false)
const editing = ref(null)
const editingRuleset = ref(null)
const saving = ref(false)
const savingRuleset = ref(false)
const form = reactive({ name: '', tool_type: 'cppcheck', parameters: '', description: '' })
const rForm = reactive({ name: '', description: '', content: '' })

const allToolTypes = ['cppcheck', 'binwalk', 'firmwalker', 'flawfinder', 'detect_secrets', 'checksec', 'trufflehog']
const otherToolTypes = allToolTypes.filter(t => t !== 'cppcheck')
const toolDescriptions = {
  cppcheck: t('toolDescCppcheck'),
  binwalk: t('toolDescBinwalk'),
  firmwalker: t('toolDescFirmwalker'),
  flawfinder: t('toolDescFlawfinder'),
  detect_secrets: t('toolDescDetectSecrets'),
  checksec: t('toolDescChecksec'),
  trufflehog: t('toolDescTrufflehog'),
}

const presetsByTool = computed(() => {
  const r = {}
  for (const p of presets.value) {
    if (!r[p.tool_type]) r[p.tool_type] = []
    r[p.tool_type].push(p)
  }
  return r
})

const countRules = (content) => {
  if (!content) return 0
  return content.split('\n').filter(l => l.trim().toLowerCase().startsWith('rule')).length
}

const load = async () => {
  const [ps, rs] = await Promise.all([presetsApi.list(), rulesetsApi.list()])
  presets.value = ps.data
  rulesets.value = rs.data
}

// ─── Preset CRUD ─────────────────────────────────────────────────────────────
const openCreate = () => {
  editing.value = null
  Object.assign(form, { name: '', tool_type: 'cppcheck', parameters: '', description: '' })
  showDialog.value = true
}
const openEdit = (row) => {
  editing.value = row.id
  Object.assign(form, { name: row.name, tool_type: row.tool_type, parameters: row.parameters, description: row.description })
  showDialog.value = true
}
const save = async () => {
  if (!form.name.trim()) { ElMessage.warning(t('name') + ' required'); return }
  saving.value = true
  try {
    if (editing.value) {
      await presetsApi.update(editing.value, { name: form.name, parameters: form.parameters, description: form.description })
    } else {
      await presetsApi.create(form)
    }
    ElMessage.success(t('presetSaved'))
    showDialog.value = false
    await load()
  } finally { saving.value = false }
}
const deletePreset = async (row) => {
  await ElMessageBox.confirm(t('confirmDeletePreset'), t('confirm'), { type: 'warning' })
  await presetsApi.delete(row.id)
  ElMessage.success(t('presetDeleted'))
  await load()
}

// ─── Ruleset CRUD ─────────────────────────────────────────────────────────────
const openCreateRuleset = () => {
  editingRuleset.value = null
  Object.assign(rForm, { name: '', description: '', content: '' })
  showRulesetDialog.value = true
}
const openEditRuleset = async (row) => {
  editingRuleset.value = row.id
  const { data } = await rulesetsApi.get(row.id)
  Object.assign(rForm, { name: data.name, description: data.description, content: data.content })
  showRulesetDialog.value = true
}
const onRulesetFile = async (file) => {
  const text = await file.raw.text()
  rForm.content = text
}
const saveRuleset = async () => {
  if (!rForm.name.trim()) { ElMessage.warning(t('rulesetName') + ' required'); return }
  savingRuleset.value = true
  try {
    if (editingRuleset.value) {
      await rulesetsApi.update(editingRuleset.value, rForm)
    } else {
      await rulesetsApi.create(rForm)
    }
    ElMessage.success(t('rulesetSaved'))
    showRulesetDialog.value = false
    await load()
  } finally { savingRuleset.value = false }
}
const deleteRuleset = async (row) => {
  await ElMessageBox.confirm(t('confirmDeleteRuleset'), t('confirm'), { type: 'warning' })
  await rulesetsApi.delete(row.id)
  ElMessage.success(t('rulesetDeleted'))
  await load()
}

onMounted(load)
</script>

<style scoped>
.page-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 24px; }
.page-title { font-size: 22px; font-weight: 700; color: #1a1f2e; margin: 0; }
.page-sub { font-size: 14px; color: #666; margin-top: 4px; }
.tool-group { margin-bottom: 28px; }
.tool-group-header { display: flex; align-items: baseline; gap: 12px; margin-bottom: 8px; }
.tool-name { font-size: 15px; font-weight: 700; color: #1a237e; font-family: monospace; }
.tool-desc { font-size: 13px; color: #666; }
.params { background: #f5f5f5; padding: 2px 6px; border-radius: 3px; font-size: 12px; word-break: break-all; }
.param-hint { font-size: 12px; color: #999; margin-top: 4px; }
/* MISRA sub-section */
.misra-section { margin-top: 16px; border: 1px dashed #c5cae9; border-radius: 6px; padding: 14px; background: #fafbff; }
.misra-header { display: flex; align-items: center; gap: 12px; margin-bottom: 10px; }
.misra-title { font-size: 13px; font-weight: 700; color: #3949ab; }
.misra-desc { font-size: 12px; color: #888; flex: 1; }
</style>
