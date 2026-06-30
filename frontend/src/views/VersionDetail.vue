<template>
  <Layout>
    <div v-if="version">
      <div class="page-header">
        <div>
          <el-breadcrumb separator="/">
            <el-breadcrumb-item :to="{ path: '/projects' }">{{ t('projects') }}</el-breadcrumb-item>
            <el-breadcrumb-item :to="{ path: `/projects/${version.project_id}` }">{{ version.project_name || t('project') }}</el-breadcrumb-item>
            <el-breadcrumb-item>{{ version.version_name }}</el-breadcrumb-item>
          </el-breadcrumb>
          <h1 class="page-title">{{ version.version_name }}</h1>
          <p class="page-sub" v-if="version.description">{{ version.description }}</p>
        </div>
        <el-button type="warning" :icon="VideoPlay" :loading="scanningAll" @click="startScanAll"
          :disabled="!hasCode && !hasFirmware">
          {{ t('scanAll') }}
        </el-button>
      </div>

      <el-tabs v-model="activeTab" type="border-card">

        <!-- ═══════════ CODE SCAN TAB ═══════════ -->
        <el-tab-pane :label="t('codeScan')" name="code">
          <div class="tab-content">

            <!-- Upload zone -->
            <div class="upload-section">
              <div class="section-title-row">
                <h3 class="section-title">{{ t('sourceCode') }}</h3>
                <el-button v-if="hasCode && !isCodeScanning" size="small" plain :icon="Delete" @click="deleteAllCode">{{ t('remove') }}</el-button>
              </div>

              <!-- Uploaded files list -->
              <div v-if="hasCode" class="artifact-list">
                <div v-for="a in version.code_artifacts" :key="a.id" class="artifact-row">
                  <el-icon color="#52c41a"><CircleCheck /></el-icon>
                  <span class="artifact-name">{{ a.original_filename }}</span>
                  <span class="artifact-size">{{ formatSize(a.file_size) }}</span>
                </div>
              </div>

              <!-- Multi-file upload — hidden while scan is running -->
              <el-upload v-if="!uploadingCode && !isCodeScanning" drag multiple :auto-upload="false"
                :on-change="onCodeChange" :show-file-list="false"
                accept=".zip,.tar.gz,.tgz,.tar.bz2,.tar,.c,.h,.cpp,.cc,.cxx,.hpp,.hh">
                <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
                <div class="el-upload__text">{{ t('dropToUpload') }} <em>{{ t('clickToUpload') }}</em></div>
                <template #tip><div class="el-upload__tip">{{ t('supportedCode') }}</div></template>
              </el-upload>
              <div v-if="uploadingCode" style="margin-top:12px">
                <el-progress :percentage="uploadProgress" status="striped" striped-flow :duration="6" />
                <div style="font-size:12px;color:#999;margin-top:4px">{{ t('uploading') }}</div>
              </div>
            </div>

            <!-- File tree -->
            <div v-if="hasCode" class="tree-section">
              <div class="section-title-row">
                <h3 class="section-title">{{ t('fileTree') }}
                  <span v-if="treeInfo" style="font-size:12px;color:#888;font-weight:400;margin-left:8px">
                    {{ treeInfo.total_files }} {{ t('files') }} / {{ treeInfo.total_dirs }} {{ t('dirs') }}
                  </span>
                </h3>
                <el-button size="small" plain @click="toggleTree">{{ showTree ? t('close') : t('fileTree') }}</el-button>
              </div>
              <div v-if="showTree" class="tree-wrap">
                <div v-if="loadingTree" style="color:#888;font-size:13px;padding:8px">{{ t('loadingTree') }}</div>
                <el-tree v-else-if="treeData.length" :data="treeData" :props="{ label: 'name', children: 'children' }"
                  node-key="name" default-expand-all :expand-on-click-node="false">
                  <template #default="{ node, data }">
                    <span class="tree-node">
                      <el-icon v-if="data.type==='dir'" color="#e6a817"><Folder /></el-icon>
                      <el-icon v-else color="#6699cc"><Document /></el-icon>
                      <span>{{ node.label }}</span>
                      <span v-if="data.type==='file'" class="tree-size">{{ formatSize(data.size) }}</span>
                    </span>
                  </template>
                </el-tree>
                <div v-else style="color:#aaa;font-size:13px;padding:8px">{{ t('noFiles') }}</div>
              </div>
            </div>

            <!-- Scan controls — hidden while scan is running -->
            <div v-if="hasCode && !isCodeScanning" class="scan-controls">
              <el-button type="primary" :icon="VideoPlay" :loading="startingCodeScan" @click="startCodeScan">
                {{ t('startCodeScan') }}
              </el-button>
              <span class="scan-hint">{{ t('usesPresets') }}</span>
            </div>

            <!-- Active scan progress log -->
            <div v-if="activeCodeScanId && activeCodeLog" class="progress-box">
              <div class="progress-title">{{ t('progressLog') }}</div>
              <pre class="progress-log" ref="codeLogEl">{{ activeCodeLog }}</pre>
            </div>

            <!-- Scan history -->
            <div class="scan-history" v-if="version.code_scans?.length">
              <h3 class="section-title">{{ t('scanHistory') }}</h3>
              <el-table :data="version.code_scans" stripe>
                <el-table-column :label="t('scanId')" prop="id" width="70" />
                <el-table-column label="文件" prop="original_filename" min-width="150" show-overflow-tooltip />
                <el-table-column :label="t('status')" width="110">
                  <template #default="{ row }">
                    <el-tag :type="statusType(row.status)" size="small">
                      <el-icon v-if="row.status==='running'" class="is-loading"><Loading /></el-icon>
                      {{ t(row.status) || row.status }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column :label="t('findings')" width="90">
                  <template #default="{ row }">
                    <span v-if="row.total_findings > 0" style="color:#e65100;font-weight:600">{{ row.total_findings }}</span>
                    <span v-else-if="row.status==='done'" style="color:#52c41a">0</span>
                    <span v-else>—</span>
                  </template>
                </el-table-column>
                <el-table-column :label="t('breakdown')" min-width="180">
                  <template #default="{ row }">
                    <div v-if="row.status==='done'" class="breakdown">
                      <el-tag v-if="row.error_count" type="danger" size="small">E:{{ row.error_count }}</el-tag>
                      <el-tag v-if="row.warning_count" type="warning" size="small">W:{{ row.warning_count }}</el-tag>
                      <el-tag v-if="row.style_count" type="primary" size="small">S:{{ row.style_count }}</el-tag>
                      <el-tag v-if="row.performance_count" type="success" size="small">P:{{ row.performance_count }}</el-tag>
                    </div>
                  </template>
                </el-table-column>
                <el-table-column :label="t('started')" width="155">
                  <template #default="{ row }">{{ formatDateTime(row.started_at) }}</template>
                </el-table-column>
                <el-table-column :label="t('actions')" width="150" fixed="right">
                  <template #default="{ row }">
                    <el-button v-if="row.status==='running'" size="small" :loading="true">{{ t('scanning') }}</el-button>
                    <el-button v-else-if="row.status==='done'" size="small" type="primary" @click="openReport('code', row.id)">{{ t('viewReport') }}</el-button>
                    <el-tooltip v-else-if="row.status==='failed'" :content="row.error_message" placement="top">
                      <span style="color:#f56c6c;font-size:12px;cursor:help">{{ t('failed') }}</span>
                    </el-tooltip>
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </div>
        </el-tab-pane>

        <!-- ═══════════ FIRMWARE SCAN TAB ═══════════ -->
        <el-tab-pane :label="t('firmwareScan')" name="firmware">
          <div class="tab-content">

            <!-- Upload firmware — hidden while any scan is running -->
            <div class="upload-section">
              <h3 class="section-title">{{ t('firmwareFile') }}</h3>
              <el-upload v-if="!uploadingFirmware && !hasAnyFwScanning" drag multiple
                :auto-upload="false" :on-change="onFirmwareChange" :show-file-list="false"
                accept=".bin,.elf,.hex,.srec,.mot,.s19,.axf">
                <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
                <div class="el-upload__text">{{ t('dropToUpload') }} <em>{{ t('clickToUpload') }}</em></div>
                <template #tip><div class="el-upload__tip">{{ t('supportedFw') }}</div></template>
              </el-upload>
              <div v-if="uploadingFirmware" style="margin-top:12px">
                <el-progress :percentage="uploadProgress" status="striped" striped-flow :duration="8" />
                <div style="font-size:12px;color:#999;margin-top:4px">{{ t('uploadingFw') }}</div>
              </div>
              <div v-if="hasAnyFwScanning && !uploadingFirmware" style="font-size:12px;color:#e6a817;margin-top:8px;padding:8px;background:#fffbe6;border-radius:4px">
                {{ t('scanAlreadyRunning') }}，{{ t('uploadPausedDuringScan') }}
              </div>
            </div>

            <!-- Per-firmware cards -->
            <div v-for="fa in version.firmware_artifacts" :key="fa.id" class="fw-card">
              <div class="fw-card-header">
                <div class="fw-file-info">
                  <el-icon color="#52c41a"><CircleCheck /></el-icon>
                  <span class="artifact-name">{{ fa.original_filename }}</span>
                  <el-tag size="small" :type="fwTypeColor(fa.file_type)">{{ fa.file_type.toUpperCase() }}</el-tag>
                  <span class="artifact-size">{{ formatSize(fa.file_size) }}</span>
                </div>
                <div class="fw-card-actions">
                  <el-button size="small" type="primary" :icon="VideoPlay"
                    :loading="startingFwMap[fa.id] || isFwScanning(fa.id)"
                    :disabled="isFwScanning(fa.id)"
                    @click="startFirmwareScan(fa.id)">
                    {{ isFwScanning(fa.id) ? t('scanning') : t('startFirmwareScan') }}
                  </el-button>
                  <el-button size="small" type="danger" plain
                    :disabled="isFwScanning(fa.id)"
                    @click="deleteFirmware(fa.id)">{{ t('remove') }}</el-button>
                </div>
              </div>

              <!-- Progress log for this firmware -->
              <div v-if="activeFwLogMap[fa.id]" class="progress-box" style="margin:8px 0 0">
                <div class="progress-title">{{ t('progressLog') }}</div>
                <pre class="progress-log">{{ activeFwLogMap[fa.id] }}</pre>
              </div>

              <!-- Latest scan badge -->
              <div v-if="fa.latest_scan" class="latest-scan-badge">
                <el-tag :type="statusType(fa.latest_scan.status)" size="small" style="margin-right:6px">
                  <el-icon v-if="fa.latest_scan.status==='running'" class="is-loading"><Loading /></el-icon>
                  {{ t(fa.latest_scan.status) || fa.latest_scan.status }}
                </el-tag>
                <span v-if="fa.latest_scan.status==='done'" style="font-size:12px;color:#888">
                  {{ fa.latest_scan.total_findings }} {{ t('findings') }}
                  &nbsp;·&nbsp;
                  <a href="#" @click.prevent="openReport('firmware', fa.latest_scan.id)" style="color:#409eff">{{ t('viewReport') }}</a>
                </span>
              </div>
            </div>

            <el-empty v-if="!version.firmware_artifacts?.length" :description="t('firmwareFile')" />

            <!-- All firmware scan history -->
            <div class="scan-history" v-if="version.firmware_scans?.length">
              <h3 class="section-title">{{ t('scanHistory') }}</h3>
              <el-table :data="version.firmware_scans" stripe>
                <el-table-column :label="t('scanId')" prop="id" width="70" />
                <el-table-column label="固件文件" prop="original_filename" min-width="160" show-overflow-tooltip />
                <el-table-column :label="t('status')" width="110">
                  <template #default="{ row }">
                    <el-tag :type="statusType(row.status)" size="small">
                      <el-icon v-if="row.status==='running'" class="is-loading"><Loading /></el-icon>
                      {{ t(row.status) || row.status }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column :label="t('findings')" width="90">
                  <template #default="{ row }">
                    <span v-if="row.total_findings > 0" style="color:#e65100;font-weight:600">{{ row.total_findings }}</span>
                    <span v-else-if="row.status==='done'" style="color:#52c41a">0</span>
                    <span v-else>—</span>
                  </template>
                </el-table-column>
                <el-table-column :label="t('started')" width="155">
                  <template #default="{ row }">{{ formatDateTime(row.started_at) }}</template>
                </el-table-column>
                <el-table-column :label="t('actions')" width="150" fixed="right">
                  <template #default="{ row }">
                    <el-button v-if="row.status==='running'" size="small" :loading="true">{{ t('scanning') }}</el-button>
                    <el-button v-else-if="row.status==='done'" size="small" type="primary" @click="openReport('firmware', row.id)">{{ t('viewReport') }}</el-button>
                    <el-tooltip v-else-if="row.status==='failed'" :content="row.error_message" placement="top">
                      <span style="color:#f56c6c;font-size:12px;cursor:help">{{ t('failed') }}</span>
                    </el-tooltip>
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </div>
        </el-tab-pane>

      </el-tabs>
    </div>
    <el-skeleton v-else :rows="6" animated />
  </Layout>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { VideoPlay, UploadFilled, CircleCheck, Loading, Delete, Folder, Document } from '@element-plus/icons-vue'
import Layout from '../components/Layout.vue'
import { versionsApi, artifactsApi, codeScansApi, firmwareScansApi } from '../api/index.js'
import { useI18n } from '../i18n.js'

const { t } = useI18n()
const route = useRoute()
const version = ref(null)
const activeTab = ref('code')
const uploadingCode = ref(false)
const uploadingFirmware = ref(false)
const uploadProgress = ref(0)
const startingCodeScan = ref(false)
const startingFwMap = ref({})   // { artifact_id: bool }
const scanningAll = ref(false)
const showTree = ref(false)
const treeData = ref([])
const treeInfo = ref(null)
const loadingTree = ref(false)
const activeCodeScanId = ref(null)
const activeCodeLog = ref('')
const activeFwLogMap = ref({})  // { artifact_id: log_text }
const codeLogEl = ref(null)

let pollTimers = []
const pollingScans = new Set()   // guards against duplicate poll timers per scan

const hasCode = computed(() => version.value?.code_artifacts?.length > 0)
const hasFirmware = computed(() => version.value?.firmware_artifacts?.length > 0)

// True when a code scan is active (started locally or found running on load)
const isCodeScanning = computed(() =>
  !!activeCodeScanId.value ||
  version.value?.code_scans?.some(s => s.status === 'running' || s.status === 'pending')
)

// True when a specific firmware artifact is actively being scanned
const isFwScanning = (artifactId) => {
  if (startingFwMap.value[artifactId]) return true
  if (activeFwLogMap.value[artifactId] !== undefined) return true
  const fa = version.value?.firmware_artifacts?.find(a => a.id === artifactId)
  const st = fa?.latest_scan?.status
  return st === 'running' || st === 'pending'
}

// True when ANY firmware artifact is scanning (used to hide the upload zone)
const hasAnyFwScanning = computed(() =>
  version.value?.firmware_artifacts?.some(fa => isFwScanning(fa.id)) || false
)

const formatSize = b => b > 1024 * 1024 ? `${(b / 1024 / 1024).toFixed(1)} MB` : `${(b / 1024).toFixed(0)} KB`
const formatDateTime = d => d ? new Date(d).toLocaleString() : '—'
const statusType = s => ({ pending: 'info', running: 'warning', done: 'success', failed: 'danger' }[s] || 'info')
const fwTypeColor = t => ({ elf: 'success', axf: 'success', hex: 'warning', srec: 'warning', mot: 'warning' }[t] || 'info')

const load = async () => {
  const { data } = await versionsApi.get(route.params.id)
  version.value = data
  // Re-poll any running scans
  for (const cs of data.code_scans || []) {
    if (cs.status === 'running' || cs.status === 'pending') {
      pollCodeScan(cs.id)
    }
  }
  for (const fs of data.firmware_scans || []) {
    if (fs.status === 'running' || fs.status === 'pending') {
      const fa = data.firmware_artifacts?.find(a => a.id === fs.artifact_id)
      if (fa) pollFwScan(fs.id, fa.id)
    }
  }
}

// ─── Code upload ──────────────────────────────────────────────────────────────
// el-upload fires on-change once per selected file; batch all with a short timer
let _pendingCodeFiles = []
let _codeUploadTimer = null

const onCodeChange = (file, fileList) => {
  _pendingCodeFiles = fileList
  if (_codeUploadTimer) clearTimeout(_codeUploadTimer)
  _codeUploadTimer = setTimeout(() => {
    _doCodeUpload([..._pendingCodeFiles])
    _pendingCodeFiles = []
    _codeUploadTimer = null
  }, 80)
}

const _doCodeUpload = async (fileList) => {
  if (uploadingCode.value) return
  uploadingCode.value = true
  uploadProgress.value = 10
  try {
    const rawFiles = fileList.map(f => f.raw).filter(Boolean)
    uploadProgress.value = 40
    await artifactsApi.uploadCode(route.params.id, rawFiles)
    uploadProgress.value = 100
    ElMessage.success(t('uploadSuccess'))
    showTree.value = false
    treeData.value = []
    treeInfo.value = null
    await load()
  } catch (e) {
    // error shown by interceptor
  } finally {
    uploadingCode.value = false
    uploadProgress.value = 0
  }
}

const deleteAllCode = async () => {
  await ElMessageBox.confirm(t('confirmDeleteCode'), t('confirm'), { type: 'warning' })
  await artifactsApi.deleteAllCode(route.params.id)
  ElMessage.success(t('removed'))
  showTree.value = false; treeData.value = []; treeInfo.value = null
  await load()
}

// ─── File tree ────────────────────────────────────────────────────────────────
const toggleTree = async () => {
  showTree.value = !showTree.value
  if (showTree.value && !treeData.value.length) {
    loadingTree.value = true
    try {
      const { data } = await artifactsApi.codeTree(route.params.id)
      treeData.value = data.tree || []
      treeInfo.value = { total_files: data.total_files, total_dirs: data.total_dirs }
    } finally {
      loadingTree.value = false
    }
  }
}

// ─── Code scan ────────────────────────────────────────────────────────────────
const startCodeScan = async () => {
  if (!hasCode.value || isCodeScanning.value) return
  const artifactId = version.value.code_artifacts[0].id
  startingCodeScan.value = true
  try {
    const { data } = await codeScansApi.start(artifactId)
    ElMessage.success(t('scanStarted') + ` #${data.id}`)
    activeCodeScanId.value = data.id
    activeCodeLog.value = ''
    await load()
    pollCodeScan(data.id)
  } finally { startingCodeScan.value = false }
}

const pollCodeScan = (scanId) => {
  const key = `code_${scanId}`
  if (pollingScans.has(key)) return
  pollingScans.add(key)
  activeCodeScanId.value = scanId
  const t2 = setInterval(async () => {
    try {
      const { data } = await codeScansApi.status(scanId)
      activeCodeLog.value = data.progress_log || ''
      await nextTick()
      if (codeLogEl.value) codeLogEl.value.scrollTop = codeLogEl.value.scrollHeight
      if (data.status !== 'running' && data.status !== 'pending') {
        clearInterval(t2)
        pullTimers.delete(t2)
        pollingScans.delete(key)
        await load()
        activeCodeScanId.value = null
        if (data.status === 'done') ElMessage.success(`${t('scanComplete')} #${scanId}: ${data.total_findings} ${t('findings')}`)
        else ElMessage.error(`${t('scanFailed')} #${scanId}`)
      }
    } catch { clearInterval(t2); pullTimers.delete(t2); pollingScans.delete(key) }
  }, 2000)
  pullTimers.add(t2)
}

// ─── Firmware upload ──────────────────────────────────────────────────────────
// el-upload fires on-change once per selected file; batch all with a short timer
let _pendingFwFiles = []
let _fwUploadTimer = null

const onFirmwareChange = (file, fileList) => {
  _pendingFwFiles = fileList
  if (_fwUploadTimer) clearTimeout(_fwUploadTimer)
  _fwUploadTimer = setTimeout(() => {
    _doFwUpload([..._pendingFwFiles])
    _pendingFwFiles = []
    _fwUploadTimer = null
  }, 80)
}

const _doFwUpload = async (fileList) => {
  if (uploadingFirmware.value) return
  uploadingFirmware.value = true
  uploadProgress.value = 20
  try {
    const rawFiles = fileList.map(f => f.raw).filter(Boolean)
    uploadProgress.value = 60
    await artifactsApi.uploadFirmware(route.params.id, rawFiles)
    uploadProgress.value = 100
    ElMessage.success(t('uploadSuccess'))
    await load()
  } catch (e) {
    // error shown by interceptor
  } finally { uploadingFirmware.value = false; uploadProgress.value = 0 }
}

const deleteFirmware = async (artifactId) => {
  if (isFwScanning(artifactId)) { ElMessage.warning(t('cannotDeleteWhileScanning')); return }
  await ElMessageBox.confirm(t('confirmDeleteFirmware'), t('confirm'), { type: 'warning' })
  await artifactsApi.deleteFirmware(artifactId)
  ElMessage.success(t('removed'))
  await load()
}

// ─── Firmware scan ────────────────────────────────────────────────────────────
const startFirmwareScan = async (artifactId) => {
  if (isFwScanning(artifactId)) { ElMessage.warning(t('scanAlreadyRunning')); return }
  startingFwMap.value[artifactId] = true
  try {
    const { data } = await firmwareScansApi.start(artifactId)
    ElMessage.success(t('scanStarted') + ` #${data.id}`)
    activeFwLogMap.value[artifactId] = ''
    await load()
    pollFwScan(data.id, artifactId)
  } finally { startingFwMap.value[artifactId] = false }
}

const pollFwScan = (scanId, artifactId) => {
  const key = `fw_${scanId}`
  if (pollingScans.has(key)) return
  pollingScans.add(key)
  const t2 = setInterval(async () => {
    try {
      const { data } = await firmwareScansApi.status(scanId)
      activeFwLogMap.value[artifactId] = data.progress_log || ''
      if (data.status !== 'running' && data.status !== 'pending') {
        clearInterval(t2)
        pullTimers.delete(t2)
        pollingScans.delete(key)
        delete activeFwLogMap.value[artifactId]
        await load()
        if (data.status === 'done') ElMessage.success(`${t('scanComplete')} #${scanId}: ${data.total_findings} ${t('findings')}`)
        else ElMessage.error(`${t('scanFailed')} #${scanId}`)
      }
    } catch { clearInterval(t2); pullTimers.delete(t2); pollingScans.delete(key) }
  }, 2000)
  pullTimers.add(t2)
}

// ─── Scan All ─────────────────────────────────────────────────────────────────
const startScanAll = async () => {
  scanningAll.value = true
  try {
    const tasks = []
    if (hasCode.value) tasks.push(startCodeScan())
    for (const fa of version.value.firmware_artifacts || []) {
      tasks.push(startFirmwareScan(fa.id))
    }
    await Promise.allSettled(tasks)
  } finally { scanningAll.value = false }
}

// ─── Report ───────────────────────────────────────────────────────────────────
const openReport = (type, scanId) => {
  const url = type === 'code' ? codeScansApi.reportUrl(scanId) : firmwareScansApi.reportUrl(scanId)
  window.open(url, '_blank')
}

// ─── Lifecycle ────────────────────────────────────────────────────────────────
const pullTimers = new Set()

onMounted(load)
onUnmounted(() => { pullTimers.forEach(clearInterval); pullTimers.clear(); pollingScans.clear() })
</script>

<style scoped>
.page-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 24px; }
.page-title { font-size: 22px; font-weight: 700; color: #1a1f2e; margin: 8px 0 4px; }
.page-sub { font-size: 14px; color: #666; }
.tab-content { padding: 8px 0; }
.upload-section { margin-bottom: 20px; }
.section-title-row { display: flex; align-items: center; gap: 10px; margin-bottom: 10px; }
.section-title { font-size: 15px; font-weight: 600; color: #333; }
.artifact-list { display: flex; flex-direction: column; gap: 6px; margin-bottom: 12px; }
.artifact-row { display: flex; align-items: center; gap: 10px; padding: 8px 12px; background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 6px; }
.artifact-name { font-weight: 500; flex: 1; font-size: 13px; }
.artifact-size { color: #888; font-size: 12px; }
/* File tree */
.tree-section { margin-bottom: 20px; }
.tree-wrap { border: 1px solid #e4e7ed; border-radius: 6px; padding: 10px; max-height: 320px; overflow-y: auto; background: #fafafa; }
.tree-node { display: flex; align-items: center; gap: 6px; font-size: 13px; }
.tree-size { font-size: 11px; color: #aaa; margin-left: 4px; }
/* Scan controls */
.scan-controls { display: flex; align-items: center; gap: 12px; margin-bottom: 20px; }
.scan-hint { font-size: 12px; color: #999; }
/* Progress log */
.progress-box { margin-bottom: 16px; border: 1px solid #e4e7ed; border-radius: 6px; overflow: hidden; }
.progress-title { padding: 6px 12px; background: #f5f7fa; font-size: 12px; font-weight: 600; color: #555; border-bottom: 1px solid #e4e7ed; }
.progress-log { padding: 10px 12px; max-height: 200px; overflow-y: auto; font-family: 'SFMono-Regular', Consolas, monospace; font-size: 12px; line-height: 1.6; color: #333; background: #1e1e1e; color: #d4d4d4; white-space: pre; margin: 0; }
/* Scan history */
.scan-history { margin-top: 16px; }
.breakdown { display: flex; gap: 4px; flex-wrap: wrap; }
/* Firmware cards */
.fw-card { border: 1px solid #e4e7ed; border-radius: 8px; padding: 14px 16px; margin-bottom: 12px; background: white; }
.fw-card-header { display: flex; justify-content: space-between; align-items: center; }
.fw-file-info { display: flex; align-items: center; gap: 10px; }
.fw-card-actions { display: flex; gap: 8px; }
.latest-scan-badge { margin-top: 8px; display: flex; align-items: center; }
</style>
