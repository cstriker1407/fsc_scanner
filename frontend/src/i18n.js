import { inject, ref } from 'vue'

export const LANG_KEY = Symbol('lang')

export const messages = {
  zh: {
    // Nav
    projects: '项目', project: '项目', projectList: '项目列表', toolPresets: '工具配置', configuration: '配置', about: '关于',
    manageProjectsDesc: '管理安全扫描项目',
    // Common
    save: '保存', cancel: '取消', delete: '删除', edit: '编辑', create: '创建',
    add: '添加', remove: '移除', confirm: '确认', name: '名称', description: '描述',
    actions: '操作', open: '打开', close: '关闭', refresh: '刷新',
    // Project
    newProject: '新建项目', projectName: '项目名称',
    noProjects: '暂无项目，创建第一个项目',
    createProject: '创建项目', editProject: '编辑项目',
    // Version
    addVersion: '添加版本', versionName: '版本号',
    noVersions: '暂无版本，添加第一个版本',
    createVersion: '创建版本', codeScanCount: '次代码扫描', fwScanCount: '次固件扫描',
    createdAt: '创建时间',
    // Scan
    codeScan: '代码扫描', firmwareScan: '固件扫描',
    startCodeScan: '开始代码扫描', startFirmwareScan: '开始固件扫描', scanAll: '全部扫描',
    sourceCode: '源代码', firmwareFile: '固件文件',
    scanHistory: '扫描记录', scanId: 'ID', status: '状态', findings: '发现数',
    started: '开始时间', viewReport: '查看报告', scanning: '扫描中...',
    breakdown: '分级', usesPresets: '使用项目 MISRA 规则集和工具预设',
    // Status
    pending: '等待', running: '运行中', done: '完成', failed: '失败',
    // Upload
    dropToUpload: '拖放文件到这里或', clickToUpload: '点击上传',
    uploading: '上传并解压中...', uploadingFw: '上传固件中...',
    supportedCode: '支持: .zip .tar.gz .tar .c .h .cpp (最大 512MB)',
    supportedFw: '支持: .bin .elf .hex .srec .axf (最大 512MB)',
    uploadSuccess: '上传成功', removed: '已移除',
    // File tree
    fileTree: '文件目录', files: '个文件', dirs: '个目录',
    loadingTree: '加载目录树...', noFiles: '暂无文件',
    // Progress
    progressLog: '扫描日志',
    // Config / presets
    misraRuleset: 'MISRA 规则集', cppcheckPreset: 'cppcheck 配置',
    binwalkPreset: 'binwalk 配置', firmwalkerPreset: 'firmwalker 配置',
    flawfinderPreset: 'flawfinder 配置', detectSecretsPreset: 'detect-secrets 配置',
    checksecPreset: 'checksec 配置', trufflehogPreset: 'trufflehog 配置',
    builtIn: '内置', default: '默认', newPreset: '新建预设',
    toolType: '工具类型', parameters: '参数',
    // Scan robustness
    scanAlreadyRunning: '扫描正在进行中，请等待完成',
    uploadPausedDuringScan: '文件上传已暂停',
    cannotDeleteWhileScanning: '扫描进行中，无法删除',
    // Messages
    projectCreated: '项目已创建', projectUpdated: '项目已更新',
    projectDeleted: '项目已删除', versionCreated: '版本已创建', versionDeleted: '版本已删除',
    scanStarted: '扫描已开始', scanComplete: '扫描完成', scanFailed: '扫描失败',
    presetSaved: '预设已保存', presetDeleted: '预设已删除',
    rulesetSaved: '规则集已保存', rulesetDeleted: '规则集已删除',
    // Confirm dialogs
    confirmDeleteProject: '删除项目？所有版本和扫描数据将丢失。',
    confirmDeleteVersion: '删除版本？所有扫描数据将丢失。',
    confirmDeleteCode: '删除已上传的代码？',
    confirmDeleteFirmware: '删除固件文件？',
    confirmDeletePreset: '删除此预设？',
    confirmDeleteRuleset: '删除此规则集？',
    // MISRA
    misraRulesets: 'MISRA 规则集', newRuleset: '新建规则集', rulesetName: '规则集名称',
    rulesetContent: '规则内容（每行一条规则）', uploadFile: '上传文件',
    editRuleset: '编辑规则集', builtinRuleset: '内置规则集（不可删除）',
    // Tool descriptions
    toolDescCppcheck: 'C/C++ 代码静态分析',
    toolDescBinwalk: '固件分析与提取',
    toolDescFirmwalker: '提取固件中的敏感数据',
    toolDescFlawfinder: '危险 C/C++ 函数调用检测',
    toolDescDetectSecrets: '硬编码凭据与密钥检测',
    toolDescChecksec: 'ELF 二进制安全加固检查',
    toolDescTrufflehog: '泄露凭据与密钥扫描',
    // Misc
    tagline: 'ISO/SAE 21434 安全工具',
    noDescription: '暂无描述',
    versions: '个版本',
    manageRulesets: '管理规则集',
  },
  en: {
    projects: 'Projects', project: 'Project', projectList: 'Projects', toolPresets: 'Tool Config', configuration: 'Configuration', about: 'About',
    manageProjectsDesc: 'Manage security scan projects',
    save: 'Save', cancel: 'Cancel', delete: 'Delete', edit: 'Edit', create: 'Create',
    add: 'Add', remove: 'Remove', confirm: 'Confirm', name: 'Name', description: 'Description',
    actions: 'Actions', open: 'Open', close: 'Close', refresh: 'Refresh',
    newProject: 'New Project', projectName: 'Project Name',
    noProjects: 'No projects yet. Create your first project.',
    createProject: 'Create Project', editProject: 'Edit Project',
    addVersion: 'Add Version', versionName: 'Version Name',
    noVersions: 'No versions yet. Add your first version.',
    createVersion: 'Create Version', codeScanCount: 'code scans', fwScanCount: 'fw scans',
    createdAt: 'Created',
    codeScan: 'Code Scan', firmwareScan: 'Firmware Scan',
    startCodeScan: 'Start Code Scan', startFirmwareScan: 'Start Firmware Scan', scanAll: 'Scan All',
    sourceCode: 'Source Code', firmwareFile: 'Firmware File',
    scanHistory: 'Scan History', scanId: 'ID', status: 'Status', findings: 'Findings',
    started: 'Started', viewReport: 'View Report', scanning: 'Scanning...',
    breakdown: 'Breakdown', usesPresets: 'Uses project MISRA ruleset and tool presets',
    pending: 'pending', running: 'running', done: 'done', failed: 'failed',
    dropToUpload: 'Drop files here or', clickToUpload: 'click to upload',
    uploading: 'Uploading and extracting...', uploadingFw: 'Uploading firmware...',
    supportedCode: 'Supports: .zip .tar.gz .tar .c .h .cpp (max 512MB)',
    supportedFw: 'Supports: .bin .elf .hex .srec .axf (max 512MB)',
    uploadSuccess: 'Upload successful', removed: 'Removed',
    fileTree: 'File Tree', files: 'files', dirs: 'dirs',
    loadingTree: 'Loading file tree...', noFiles: 'No files',
    progressLog: 'Scan Log',
    misraRuleset: 'MISRA Ruleset', cppcheckPreset: 'cppcheck Preset',
    binwalkPreset: 'binwalk Preset', firmwalkerPreset: 'firmwalker Preset',
    flawfinderPreset: 'flawfinder Preset', detectSecretsPreset: 'detect-secrets Preset',
    checksecPreset: 'checksec Preset', trufflehogPreset: 'trufflehog Preset',
    builtIn: 'built-in', default: 'default', newPreset: 'New Preset',
    toolType: 'Tool Type', parameters: 'Parameters',
    projectCreated: 'Project created', projectUpdated: 'Project updated',
    projectDeleted: 'Project deleted', versionCreated: 'Version created', versionDeleted: 'Version deleted',
    scanStarted: 'Scan started', scanComplete: 'Scan complete', scanFailed: 'Scan failed',
    presetSaved: 'Preset saved', presetDeleted: 'Preset deleted',
    rulesetSaved: 'Ruleset saved', rulesetDeleted: 'Ruleset deleted',
    scanAlreadyRunning: 'Scan already in progress, please wait',
    uploadPausedDuringScan: 'File upload paused during scan',
    cannotDeleteWhileScanning: 'Cannot delete while scanning',
    confirmDeleteProject: 'Delete project? All versions and scan data will be lost.',
    confirmDeleteVersion: 'Delete version? All scan data will be lost.',
    confirmDeleteCode: 'Remove uploaded code?',
    confirmDeleteFirmware: 'Remove firmware file?',
    confirmDeletePreset: 'Delete this preset?',
    confirmDeleteRuleset: 'Delete this ruleset?',
    misraRulesets: 'MISRA Rulesets', newRuleset: 'New Ruleset', rulesetName: 'Ruleset Name',
    rulesetContent: 'Ruleset content (one rule per line)', uploadFile: 'Upload File',
    editRuleset: 'Edit Ruleset', builtinRuleset: 'Built-in ruleset (cannot be deleted)',
    toolDescCppcheck: 'Static analysis for C/C++ code',
    toolDescBinwalk: 'Firmware analysis and extraction',
    toolDescFirmwalker: 'Sensitive data search in extracted firmware',
    toolDescFlawfinder: 'Dangerous C/C++ function call detection',
    toolDescDetectSecrets: 'Hardcoded credentials and secret detection',
    toolDescChecksec: 'ELF binary security hardening check',
    toolDescTrufflehog: 'Leaked credentials and secret scanning',
    tagline: 'ISO/SAE 21434 Security Tooling',
    noDescription: 'No description',
    versions: 'versions',
    manageRulesets: 'Manage Rulesets',
  },
}

export function useI18n() {
  const lang = inject(LANG_KEY, ref('zh'))
  const t = (key) => messages[lang.value]?.[key] ?? messages.en[key] ?? key
  return { t, lang }
}
