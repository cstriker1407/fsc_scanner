<template>
  <Layout>
    <div class="about-page">

      <!-- Header -->
      <div class="about-header">
        <div class="about-logo">🔐</div>
        <div>
          <h1 class="about-title">FSC Scanner</h1>
          <div class="about-version-badge">v{{ CURRENT_VERSION }}</div>
          <p class="about-subtitle">
            <span v-if="lang==='zh'">面向 ISO/SAE 21434 的汽车网络安全静态扫描工具</span>
            <span v-else>Automotive Cybersecurity Static Scanner for ISO/SAE 21434</span>
          </p>
        </div>
      </div>

      <div class="about-grid">

        <!-- Author -->
        <el-card class="about-card about-card-full" shadow="never">
          <template #header>
            <span class="card-title">{{ lang==='zh' ? '作者与联系方式' : 'Author & Contact' }}</span>
          </template>
          <div class="author-section">
            <div class="author-avatar">👨‍💻</div>
            <div class="author-info">
              <div class="author-desc" v-if="lang==='zh'">
                汽车网络安全工程师 · ISO/SAE 21434 从业者
              </div>
              <div class="author-desc" v-else>
                Automotive Cybersecurity Engineer · ISO/SAE 21434 Practitioner
              </div>
              <div class="author-links">
                <a href="https://cstriker1407.blog.csdn.net/" target="_blank" class="author-link">
                  🌐 cstriker1407.blog.csdn.net
                </a>
              </div>
              <div class="author-note" v-if="lang==='zh'">
                如有问题反馈、功能建议或合作意向，欢迎通过上述网站联系。
              </div>
              <div class="author-note" v-else>
                For bug reports, feature requests, or collaboration inquiries, please reach out via the website above.
              </div>
            </div>
          </div>
          <el-divider />
          <div class="license-note">
            <span v-if="lang==='zh'">
              本工具集成的开源扫描器（cppcheck、flawfinder、binwalk 等）各自遵循其原始开源协议。
              FSC Scanner 本身为自由使用的内部工具，不提供商业授权。
            </span>
            <span v-else>
              The open-source scanners integrated by this tool (cppcheck, flawfinder, binwalk, etc.)
              each follow their own original open-source licenses.
              FSC Scanner itself is a free internal tool and carries no commercial license.
            </span>
          </div>
        </el-card>

        <!-- Why we built this -->
        <el-card class="about-card" shadow="never">
          <template #header>
            <span class="card-title">{{ lang==='zh' ? '项目背景' : 'Background' }}</span>
          </template>
          <div class="card-body" v-if="lang==='zh'">
            <p>
              ISO/SAE 21434《道路车辆 — 网络安全工程》要求主机厂和供应商在整个产品生命周期内持续开展网络安全活动，
              其中包括对车载软件和固件进行系统性的威胁分析与代码审查。
            </p>
            <p>
              大型整车厂和 Tier-1 供应商通常使用商业工具（Coverity、Klocwork、LDRA 等），
              但这些工具对小型 Tier-2 / Tier-3 供应商而言授权费用高昂，部署复杂。
            </p>
            <p>
              <strong>FSC Scanner</strong> 的目标是为小型汽车软件团队提供一套
              <strong>自托管、免许可费、开箱即用</strong>的合规辅助工具，
              将主流开源静态分析工具整合到统一的工作流中，输出符合 21434 审计要求的扫描报告。
            </p>
          </div>
          <div class="card-body" v-else>
            <p>
              ISO/SAE 21434 "Road Vehicles — Cybersecurity Engineering" requires OEMs and suppliers
              to conduct ongoing cybersecurity activities throughout the product lifecycle, including
              systematic threat analysis and code review of in-vehicle software and firmware.
            </p>
            <p>
              Large OEMs and Tier-1 suppliers use commercial tools (Coverity, Klocwork, LDRA, etc.),
              but these are prohibitively expensive for small Tier-2 / Tier-3 suppliers.
            </p>
            <p>
              <strong>FSC Scanner</strong> aims to give small automotive software teams a
              <strong>self-hosted, license-free, ready-to-run</strong> compliance aid —
              integrating mainstream open-source static analysis tools into a unified workflow
              and producing scan reports that satisfy 21434 audit requirements.
            </p>
          </div>
        </el-card>

        <!-- Tool stack -->
        <el-card class="about-card" shadow="never">
          <template #header>
            <span class="card-title">{{ lang==='zh' ? '集成工具' : 'Integrated Tools' }}</span>
          </template>
          <div class="tool-list">
            <div v-for="tool in tools" :key="tool.name" class="tool-row">
              <code class="tool-name">{{ tool.name }}</code>
              <span class="tool-role">{{ lang==='zh' ? tool.zh : tool.en }}</span>
            </div>
          </div>
        </el-card>

        <!-- Version history -->
        <el-card class="about-card about-card-full" shadow="never">
          <template #header>
            <span class="card-title">{{ lang==='zh' ? '版本更新记录' : 'Changelog' }}</span>
          </template>
          <div class="changelog">
            <div v-for="entry in changelog" :key="entry.version" class="changelog-entry">
              <div class="changelog-version-row">
                <span class="changelog-version">{{ entry.version }}</span>
                <span class="changelog-date">{{ entry.date }}</span>
                <el-tag v-if="entry.version === CURRENT_VERSION" size="small" type="success">
                  {{ lang==='zh' ? '当前版本' : 'Current' }}
                </el-tag>
              </div>
              <ul class="changelog-items">
                <li v-for="item in (lang==='zh' ? entry.zh : entry.en)" :key="item">{{ item }}</li>
              </ul>
            </div>
          </div>
        </el-card>


      </div>
    </div>
  </Layout>
</template>

<script setup>
import Layout from '../components/Layout.vue'
import { useI18n } from '../i18n.js'

const { lang } = useI18n()

const CURRENT_VERSION = '1.0.7'

const tools = [
  { name: 'cppcheck',        zh: 'C/C++ 代码静态分析，内置 MISRA C 2012 插件',      en: 'C/C++ static analysis with MISRA C 2012 addon' },
  { name: 'flawfinder',      zh: '危险 C/C++ 函数调用检测（CWE 映射）',              en: 'Dangerous C/C++ function call detection (CWE-mapped)' },
  { name: 'detect-secrets',  zh: '源码中的硬编码凭据与密钥检测',                     en: 'Hardcoded credentials and secrets in source code' },
  { name: 'binwalk',         zh: '固件签名识别与文件系统提取',                        en: 'Firmware signature scanning and filesystem extraction' },
  { name: 'firmwalker',      zh: '提取目录中的密码、密钥、证书等敏感数据',            en: 'Sensitive data search in extracted firmware directories' },
  { name: 'checksec',        zh: 'ELF 二进制安全加固检查（NX/PIE/RELRO/Canary）',    en: 'ELF binary hardening checks (NX/PIE/RELRO/Canary)' },
  { name: 'trufflehog',      zh: '深度凭据与密钥泄漏扫描',                           en: 'Deep credential and secret leak scanning' },
]

const changelog = [
  {
    version: '1.0.7',
    date: '2025-06',
    zh: [
      '修复版本详情页面包屑显示固定文字"项目"，现在正确显示实际项目名称',
      '修复固件扫描进行时上传区域提示文字乱码（"disabled"）问题',
      '修复扫描完成后重复弹出 toast 通知的问题（pollingScans 去重守卫）',
      '项目/版本删除前检查是否有正在运行的扫描，防止误操作（后端 409 保护）',
      '固件分析报告：页面宽度、表头冻结、回顶部按钮与代码报告样式统一',
      '完善 TECHNICAL.md 技术文档（完整数据库字段表、API 路由总览、前端页面说明）',
    ],
    en: [
      'Fixed breadcrumb in version detail showing literal "Project" instead of actual project name',
      'Fixed garbled upload-disabled notice text ("disabled") during firmware scan',
      'Fixed duplicate toast notifications on scan completion via pollingScans dedup guard',
      'Backend 409 protection: block project/version deletion while scans are running',
      'Firmware report: page width, sticky header, back-to-top button now consistent with code report',
      'Expanded TECHNICAL.md with full DB field tables, API routes, and frontend page reference',
    ],
  },
  {
    version: '1.0.6',
    date: '2025-06',
    zh: [
      '扫描报告全面重设计：正式审计文档风格，去除 Dashboard 渐变色，采用深蓝文档头 + 全框线表格',
      '报告表头冻结 + 返回顶部按钮，大报告阅读更便捷',
      '代码报告增加版本号和完整分析文件列表显示',
      '报告 API 改为实时渲染（从数据库重建），模板更新后无需重新扫描',
      '删除项目时同步清除所有本地文件（上传、提取目录、报告）',
      '修复解压路径穿越安全漏洞（zip slip / tar traversal）',
    ],
    en: [
      'Full report redesign: formal audit document style, dark-navy header, full-border grid table',
      'Sticky table header and back-to-top button for large reports',
      'Code reports now show version name and full uploaded file list',
      'Report API re-renders from DB in real-time — template changes are instant',
      'Project deletion now removes all associated files (uploads, extracts, reports)',
      'Fixed archive path-traversal security issue (zip slip / tar traversal)',
    ],
  },
  {
    version: '1.0.5',
    date: '2025-06',
    zh: [
      '大固件优化：签名扫描自动限制前 50 MB（--length），专用超时 120s，避免整体卡死',
      '代码上传改为增量追加模式，新增文件不再覆盖已有文件',
      '固件支持多文件批量上传（与代码上传保持一致）',
      '修复扫描中仍可上传/删除的竞争状态，完善 UI 防护逻辑',
    ],
    en: [
      'Large firmware optimization: signature scan auto-limited to first 50 MB (--length), dedicated 120s timeout',
      'Code upload changed to incremental append mode — new files no longer overwrite existing ones',
      'Firmware now supports multi-file batch upload (consistent with code upload)',
      'Fixed race condition allowing upload/delete during active scan; improved UI guard logic',
    ],
  },
  {
    version: '1.0.4',
    date: '2025-06',
    zh: [
      '多固件文件独立上传、各自扫描、各出独立报告',
      '全部扫描（Scan All）按钮，代码扫描和所有固件扫描并发执行',
      '每个固件卡片独立显示实时扫描进度日志',
      '扫描进行中禁止重复发起扫描或删除固件，防止异常状态',
    ],
    en: [
      'Multiple firmware files: each uploaded, scanned, and reported independently',
      'Scan All button: concurrent code scan + all firmware scans',
      'Per-firmware real-time progress log',
      'Prevent duplicate scan start or deletion while scan is in progress',
    ],
  },
  {
    version: '1.0.3',
    date: '2025-06',
    zh: [
      '修复 flawfinder CSV 列名大小写问题（Warning vs warning），消息内容不再为空',
      '修复 detect-secrets 目录扫描失败（改用 --all-files + cwd 模式）',
      '修复 MISRA cppcheck 插件产生 11,403 条误报的正则解析 Bug',
      '固件报告格式统一为平铺表格，修复类似显示 Bug',
    ],
    en: [
      'Fix flawfinder CSV column name case mismatch (Warning vs warning) — messages no longer blank',
      'Fix detect-secrets directory scan failure — switched to --all-files + cwd mode',
      'Fix MISRA cppcheck addon producing 11,403 false-positive findings (regex parser bug)',
      'Unified firmware report to flat table format, fixed similar display bugs',
    ],
  },
  {
    version: '1.0.2',
    date: '2025-06',
    zh: [
      '新增中英文双语界面切换（EN / 中 切换按钮）',
      'MISRA 规则集管理移入 cppcheck 配置区（不再独立菜单）',
      '编辑项目对话框支持所有工具预设选择',
      '代码和固件报告重构为统一平铺表格，支持按严重性/工具过滤',
    ],
    en: [
      'Bilingual UI toggle (Chinese / English)',
      'MISRA ruleset management merged under cppcheck config (removed standalone menu)',
      'Edit project dialog covers all tool preset selectors',
      'Code and firmware reports redesigned as unified flat tables with severity/tool filtering',
    ],
  },
  {
    version: '1.0.1',
    date: '2025-06',
    zh: [
      '代码上传支持多文件批量选择（压缩包与源文件混合上传）',
      '上传后展示提取文件目录树（最深 5 层）',
      '实时扫描进度日志（SQLite 轮询，每 2 秒刷新）',
      '固件扫描工具执行顺序优化：快速工具优先（checksec → binwalk → firmwalker → trufflehog）',
    ],
    en: [
      'Multi-file code upload: archives and source files can be mixed in one batch',
      'File tree preview after upload (up to 5 levels deep)',
      'Real-time scan progress log (SQLite polling every 2 s)',
      'Firmware tool execution order optimized: fast tools first (checksec → binwalk → firmwalker → trufflehog)',
    ],
  },
  {
    version: '1.0.0',
    date: '2025-06',
    zh: [
      '项目与版本管理（多项目 / 多版本）',
      '代码扫描：cppcheck + MISRA C 2012 + flawfinder + detect-secrets',
      '固件扫描：binwalk + firmwalker + checksec + trufflehog',
      '工具预设与 MISRA 规则集管理',
      'HTML 扫描报告，单文件可独立查看',
      'Docker 一键部署，SQLite 持久化，无外部依赖',
    ],
    en: [
      'Project and version management (multi-project / multi-version)',
      'Code scan: cppcheck + MISRA C 2012 + flawfinder + detect-secrets',
      'Firmware scan: binwalk + firmwalker + checksec + trufflehog',
      'Tool preset and MISRA ruleset management',
      'HTML scan reports, single-file portable',
      'One-command Docker deploy, SQLite persistence, no external dependencies',
    ],
  },
]
</script>

<style scoped>
.about-page { max-width: 960px; margin: 0 auto; }

/* Header */
.about-header { display: flex; align-items: center; gap: 20px; margin-bottom: 28px; padding: 24px; background: #fff; border-radius: 8px; box-shadow: 0 1px 4px rgba(0,0,0,0.08); }
.about-logo { font-size: 48px; line-height: 1; }
.about-title { font-size: 26px; font-weight: 800; color: #1a237e; margin: 0 0 6px; }
.about-version-badge { display: inline-block; background: #e8eaf6; color: #3949ab; font-size: 12px; font-weight: 700; padding: 2px 10px; border-radius: 12px; margin-bottom: 8px; font-family: monospace; }
.about-subtitle { font-size: 14px; color: #666; margin: 0; }

/* Grid */
.about-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.about-card { border: 1px solid #e8eaf6; }
.about-card-full { grid-column: 1 / -1; }
.card-title { font-size: 14px; font-weight: 700; color: #1a237e; }

/* Background */
.card-body { font-size: 14px; color: #444; line-height: 1.8; }
.card-body p { margin: 0 0 12px; }
.card-body p:last-child { margin-bottom: 0; }

/* Tools */
.tool-list { display: flex; flex-direction: column; gap: 10px; }
.tool-row { display: flex; align-items: flex-start; gap: 12px; }
.tool-name { background: #f0f2ff; color: #3949ab; font-size: 12px; padding: 2px 8px; border-radius: 4px; min-width: 120px; white-space: nowrap; font-family: monospace; }
.tool-role { font-size: 13px; color: #555; line-height: 1.5; }

/* Changelog */
.changelog { display: flex; flex-direction: column; gap: 0; }
.changelog-entry { padding: 16px 0; border-bottom: 1px solid #f0f0f0; }
.changelog-entry:last-child { border-bottom: none; padding-bottom: 0; }
.changelog-version-row { display: flex; align-items: center; gap: 12px; margin-bottom: 8px; }
.changelog-version { font-size: 15px; font-weight: 700; color: #1a237e; font-family: monospace; }
.changelog-date { font-size: 12px; color: #999; }
.changelog-items { margin: 0; padding-left: 20px; }
.changelog-items li { font-size: 13px; color: #555; line-height: 1.7; }

/* Author */
.author-section { display: flex; align-items: flex-start; gap: 20px; }
.author-avatar { font-size: 42px; line-height: 1; }
.author-info { flex: 1; }
.author-desc { font-size: 14px; color: #555; margin-bottom: 10px; }
.author-links { display: flex; gap: 16px; margin-bottom: 10px; flex-wrap: wrap; }
.author-link { display: inline-flex; align-items: center; gap: 6px; font-size: 14px; color: #3949ab; text-decoration: none; font-weight: 600; }
.author-link:hover { text-decoration: underline; }
.author-note { font-size: 13px; color: #888; }
.license-note { font-size: 12px; color: #aaa; line-height: 1.7; }
</style>
