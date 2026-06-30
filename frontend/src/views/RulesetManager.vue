<template>
  <Layout>
    <div class="page-header">
      <div>
        <h1 class="page-title">MISRA Rulesets</h1>
        <p class="page-sub">Manage MISRA C rule sets. Projects select one at creation time.</p>
      </div>
      <el-button type="primary" :icon="Plus" @click="openCreate">New Ruleset</el-button>
    </div>

    <el-table :data="rulesets" stripe>
      <el-table-column label="Name" prop="name" min-width="200">
        <template #default="{ row }">
          {{ row.name }}
          <el-tag v-if="row.is_builtin" size="small" type="info" style="margin-left:6px">built-in</el-tag>
          <el-tag v-if="row.is_default" size="small" type="success" style="margin-left:6px">default</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="Description" prop="description" min-width="260" />
      <el-table-column label="Created" width="130">
        <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="Actions" width="180" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openEdit(row)">Edit</el-button>
          <el-button size="small" type="danger" plain :disabled="!!row.is_builtin" @click="deleteRuleset(row)">Delete</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="showDialog" :title="editing ? 'Edit Ruleset' : 'New Ruleset'" width="780px">
      <el-form :model="form" label-width="120px">
        <el-form-item label="Name" required>
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="Description">
          <el-input v-model="form.description" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="Rules Content">
          <div style="width:100%">
            <div class="rule-toolbar">
              <span class="rule-hint">Format: "Rule X.Y" on one line, description on the next line</span>
              <el-upload :auto-upload="false" :on-change="onRuleFileChange" :show-file-list="false" accept=".cfg,.txt">
                <el-button size="small" :icon="Upload">Upload .cfg File</el-button>
              </el-upload>
            </div>
            <el-input v-model="form.content" type="textarea" :rows="16" placeholder="Rule 1.1&#10;Description of rule 1.1&#10;Rule 1.2&#10;Description of rule 1.2" font-family="monospace" />
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showDialog = false">Cancel</el-button>
        <el-button type="primary" :loading="saving" @click="save">Save</el-button>
      </template>
    </el-dialog>
  </Layout>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Upload } from '@element-plus/icons-vue'
import Layout from '../components/Layout.vue'
import { rulesetsApi } from '../api/index.js'

const rulesets = ref([])
const showDialog = ref(false)
const editing = ref(null)
const saving = ref(false)
const form = reactive({ name: '', description: '', content: '' })

const formatDate = d => d ? new Date(d).toLocaleDateString() : ''

const load = async () => {
  const { data } = await rulesetsApi.list()
  rulesets.value = data
}

const openCreate = () => {
  editing.value = null
  Object.assign(form, { name: '', description: '', content: '' })
  showDialog.value = true
}

const openEdit = async (row) => {
  editing.value = row.id
  const { data } = await rulesetsApi.get(row.id)
  Object.assign(form, { name: data.name, description: data.description, content: data.content })
  showDialog.value = true
}

const onRuleFileChange = (file) => {
  const reader = new FileReader()
  reader.onload = e => { form.content = e.target.result }
  reader.readAsText(file.raw)
}

const save = async () => {
  if (!form.name.trim()) { ElMessage.warning('Name required'); return }
  saving.value = true
  try {
    if (editing.value) {
      await rulesetsApi.update(editing.value, form)
      ElMessage.success('Ruleset updated')
    } else {
      await rulesetsApi.create(form)
      ElMessage.success('Ruleset created')
    }
    showDialog.value = false
    await load()
  } finally { saving.value = false }
}

const deleteRuleset = async (row) => {
  await ElMessageBox.confirm(`Delete ruleset "${row.name}"?`, 'Confirm', { type: 'warning' })
  await rulesetsApi.delete(row.id)
  ElMessage.success('Deleted')
  await load()
}

onMounted(load)
</script>

<style scoped>
.page-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 24px; }
.page-title { font-size: 22px; font-weight: 700; color: #1a1f2e; margin: 0; }
.page-sub { font-size: 14px; color: #666; margin-top: 4px; }
.rule-toolbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
.rule-hint { font-size: 12px; color: #999; }
</style>
