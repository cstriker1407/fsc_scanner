# FSC Scanner — 技术文档

## 系统架构

```text
┌─────────────────────────────────────────────┐
│              Docker 容器                     │
│                                             │
│  ┌──────────────┐    ┌───────────────────┐  │
│  │  Vue3 + Vite │    │  FastAPI (uvicorn) │  │
│  │  (SPA 静态)  │◄───│  + BackgroundTasks │  │
│  └──────────────┘    └────────┬──────────┘  │
│                               │              │
│                    ┌──────────▼──────────┐   │
│                    │  SQLite (aiosqlite) │   │
│                    └─────────────────────┘   │
│                               │              │
│                    ┌──────────▼──────────┐   │
│                    │  /data Volume       │   │
│                    │  uploads/ extracts/ │   │
│                    │  reports/ rules/    │   │
│                    └─────────────────────┘   │
└─────────────────────────────────────────────┘
```

### 技术栈

| 层级 | 技术选型 |
| --- | --- |
| 前端 | Vue 3 + Element Plus + Vite |
| 后端 | FastAPI + uvicorn（单 worker） |
| 数据库 | SQLite（通过 aiosqlite 异步访问） |
| 扫描任务 | Python ThreadPoolExecutor（max_workers=4）+ BackgroundTasks |
| 容器 | Docker（python:3.12-slim，单阶段构建） |
| 国际化 | 自定义 provide/inject 模式（中文/英文切换） |

---

## 目录结构

```text
FSC/
├── Dockerfile
├── README.md
├── TECHNICAL.md
├── scripts/
│   ├── win/
│   │   ├── build.bat        # Windows：构建镜像
│   │   └── run.bat          # Windows：启动容器
│   └── linux/
│       ├── build.sh         # Linux/macOS：构建镜像
│       └── run.sh           # Linux/macOS：启动容器
├── frontend/
│   ├── src/
│   │   ├── views/           # 页面组件
│   │   ├── components/      # 布局、通用 UI
│   │   ├── api/             # Axios 接口封装
│   │   ├── router/          # Vue Router
│   │   └── i18n.js          # 中英文字符串映射
│   └── vite.config.js
└── backend/
    ├── main.py              # FastAPI 应用入口
    ├── config.py            # 路径、超时、默认值
    ├── database.py          # Schema、初始化、迁移
    ├── routers/             # API 路由
    │   ├── projects.py
    │   ├── versions.py
    │   ├── artifacts.py     # 文件上传、目录树
    │   ├── code_scans.py
    │   ├── firmware_scans.py
    │   ├── rulesets.py      # MISRA 规则集管理
    │   └── tool_presets.py  # 工具参数预设管理
    ├── tasks/               # 后台扫描任务
    │   ├── code_scan_task.py
    │   └── firmware_scan_task.py
    ├── scanners/            # 各工具调用封装
    │   ├── cppcheck_scanner.py
    │   ├── flawfinder_scanner.py
    │   ├── detect_secrets_scanner.py
    │   ├── binwalk_scanner.py
    │   ├── firmwalker_scanner.py
    │   ├── checksec_scanner.py
    │   └── trufflehog_scanner.py
    ├── reports/             # 报告渲染逻辑
    │   ├── code_report.py
    │   └── firmware_report.py
    ├── templates/           # Jinja2 HTML 报告模板
    │   ├── code_report.html
    │   └── firmware_report.html
    ├── static/              # 构建后的 Vue SPA（由构建脚本写入）
    └── data/                # 内置 MISRA 规则集、firmwalker.sh
```

---

## 数据库结构

### 表关系层级

独立配置表（不随项目级联删除）：

```text
misra_rulesets（MISRA 规则集）
tool_presets（工具参数预设）
```

项目数据级联树（删除父记录时子记录自动删除）：

```text
projects（项目）
  └── project_versions（版本）  ON DELETE CASCADE
        ├── code_artifacts（代码制品）  ON DELETE CASCADE
        │     └── code_scans（代码扫描）  ON DELETE CASCADE
        │           └── code_findings（代码发现项）  ON DELETE CASCADE
        └── firmware_artifacts（固件制品）  ON DELETE CASCADE
              └── firmware_scans（固件扫描）  ON DELETE CASCADE
                    └── firmware_findings（固件发现项）  ON DELETE CASCADE
```

`projects` 通过外键引用 `misra_rulesets` 和 `tool_presets`（`ON DELETE SET NULL`，规则集删除后项目不受影响）。

设计要点：

- 初始化时设置 `PRAGMA foreign_keys = ON`，所有级联删除均由数据库层强制执行。
- `firmware_scans.firmware_info` 以 JSON TEXT 格式存储 binwalk 解析出的固件元数据。
- `code_scans` / `firmware_scans` 含 `progress_log` TEXT 字段，扫描过程中实时追加日志，前端每 2 秒轮询一次。
- 扫描启动时将工具参数和规则集**快照**保存到扫描记录，历史报告不受后续配置变更影响。

### 完整字段说明

#### misra_rulesets

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER PK | 自增主键 |
| name | TEXT | 规则集名称 |
| description | TEXT | 描述 |
| content | TEXT | 规则集文件内容（cppcheck addon JSON/cfg 格式） |
| is_default | INTEGER | 1=系统默认 |
| is_builtin | INTEGER | 1=内置，内置记录不可删除 |
| created_at | TEXT | 创建时间（ISO 8601） |

#### tool_presets

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER PK | 自增主键 |
| name | TEXT | 预设名称 |
| tool_type | TEXT | 工具类型，枚举值：`cppcheck` / `binwalk` / `firmwalker` / `flawfinder` / `detect_secrets` / `checksec` / `trufflehog` |
| parameters | TEXT | 传给工具的命令行参数字符串 |
| description | TEXT | 描述 |
| is_default | INTEGER | 1=该工具的默认预设 |
| is_builtin | INTEGER | 1=内置，不可删除 |
| created_at | TEXT | 创建时间 |

#### projects

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER PK | 自增主键 |
| name | TEXT | 项目名称 |
| description | TEXT | 项目描述 |
| misra_ruleset_id | INTEGER FK | 绑定的 MISRA 规则集（可为 NULL） |
| cppcheck_preset_id | INTEGER FK | cppcheck 参数预设 |
| binwalk_preset_id | INTEGER FK | binwalk 参数预设 |
| firmwalker_preset_id | INTEGER FK | firmwalker 参数预设 |
| flawfinder_preset_id | INTEGER FK | flawfinder 参数预设 |
| detect_secrets_preset_id | INTEGER FK | detect-secrets 参数预设 |
| checksec_preset_id | INTEGER FK | checksec 参数预设 |
| trufflehog_preset_id | INTEGER FK | trufflehog 参数预设 |
| created_at | TEXT | 创建时间 |
| updated_at | TEXT | 最后修改时间 |

#### project_versions

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER PK | 自增主键 |
| project_id | INTEGER FK | 所属项目 |
| version_name | TEXT | 版本号字符串（如 v1.0.0） |
| description | TEXT | 版本描述 |
| created_at | TEXT | 创建时间 |

#### code_artifacts

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER PK | 自增主键 |
| version_id | INTEGER FK | 所属版本 |
| original_filename | TEXT | 上传时的原始文件名 |
| stored_path | TEXT | 服务器上的完整存储路径 |
| file_size | INTEGER | 文件大小（字节） |
| uploaded_at | TEXT | 上传时间 |

注：同一版本可上传多个代码制品；同名文件重复上传时执行 upsert（更新 file_size）。代码文件解压到 `extracts/code/{version_id}/` 目录，多次上传为追加模式。

#### firmware_artifacts

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER PK | 自增主键 |
| version_id | INTEGER FK | 所属版本 |
| original_filename | TEXT | 上传时的原始文件名 |
| file_type | TEXT | 自动识别：`elf` / `hex` / `srec` / `bin`（默认） |
| stored_path | TEXT | 服务器上的完整存储路径 |
| file_size | INTEGER | 文件大小（字节） |
| uploaded_at | TEXT | 上传时间 |

#### code_scans

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER PK | 自增主键 |
| artifact_id | INTEGER FK | 触发扫描的代码制品 |
| version_id | INTEGER | 冗余字段，方便查询 |
| project_id | INTEGER | 冗余字段，方便查询 |
| status | TEXT | `pending` / `running` / `done` / `error` |
| progress_log | TEXT | 实时扫描日志（前端每 2 秒轮询） |
| misra_ruleset_snapshot | TEXT | 启动时快照的规则集内容 |
| cppcheck_params_snapshot | TEXT | 启动时快照的 cppcheck 参数 |
| flawfinder_params_snapshot | TEXT | 启动时快照的 flawfinder 参数 |
| detect_secrets_params_snapshot | TEXT | 启动时快照的 detect-secrets 参数 |
| total_findings | INTEGER | 发现项总数 |
| error_count | INTEGER | severity=error 的数量 |
| warning_count | INTEGER | severity=warning 的数量 |
| style_count | INTEGER | severity=style 的数量 |
| performance_count | INTEGER | severity=performance 的数量 |
| information_count | INTEGER | severity=information 的数量 |
| error_message | TEXT | 扫描失败时的错误信息 |
| started_at | TEXT | 扫描开始时间 |
| finished_at | TEXT | 扫描结束时间 |
| created_at | TEXT | 记录创建时间 |

#### code_findings

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER PK | 自增主键 |
| scan_id | INTEGER FK | 所属代码扫描 |
| tool | TEXT | 来源工具：`cppcheck` / `flawfinder` / `detect-secrets` |
| file_path | TEXT | 发现问题的文件路径（相对于解压目录） |
| line_number | INTEGER | 行号（0=未知） |
| severity | TEXT | `error` / `warning` / `style` / `performance` / `information` |
| rule_id | TEXT | 规则标识（如 `MISRA-C-2012-Rule-14.4`、CWE ID） |
| message | TEXT | 问题描述 |
| context | TEXT | 代码上下文片段（flawfinder 提供） |

#### firmware_scans

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER PK | 自增主键 |
| artifact_id | INTEGER FK | 触发扫描的固件制品 |
| version_id | INTEGER | 冗余字段 |
| project_id | INTEGER | 冗余字段 |
| status | TEXT | `pending` / `running` / `done` / `error` |
| progress_log | TEXT | 实时扫描日志 |
| binwalk_params_snapshot | TEXT | 启动时快照的 binwalk 参数 |
| firmwalker_params_snapshot | TEXT | 启动时快照的 firmwalker 参数 |
| checksec_params_snapshot | TEXT | 启动时快照的 checksec 参数 |
| trufflehog_params_snapshot | TEXT | 启动时快照的 trufflehog 参数 |
| total_findings | INTEGER | 发现项总数 |
| error_message | TEXT | 扫描失败时的错误信息 |
| firmware_info | TEXT | JSON，binwalk 解析出的固件元数据（文件名、大小、类型、组件数量） |
| started_at | TEXT | 扫描开始时间 |
| finished_at | TEXT | 扫描结束时间 |
| created_at | TEXT | 记录创建时间 |

#### firmware_findings

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER PK | 自增主键 |
| scan_id | INTEGER FK | 所属固件扫描 |
| tool | TEXT | 来源工具：`binwalk` / `firmwalker` / `checksec` / `trufflehog` |
| category | TEXT | 发现类别（如 `password` / `certificate` / `elf_security` / `secret`） |
| severity | TEXT | `critical` / `high` / `medium` / `info` |
| file_path | TEXT | 发现问题的文件路径 |
| line_number | INTEGER | 行号（0=未知） |
| content | TEXT | 发现内容摘要 |
| raw_output | TEXT | 工具原始输出 |

---

## API 路由总览

所有接口前缀均为 `/api`，返回 JSON（报告接口除外）。

### 项目 `/api/projects`

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/projects` | 项目列表（含版本数、MISRA 规则集名称） |
| POST | `/api/projects` | 创建项目 |
| GET | `/api/projects/{id}` | 项目详情（含版本列表、每版本扫描数） |
| PUT | `/api/projects/{id}` | 更新项目（名称、描述、工具预设绑定） |
| DELETE | `/api/projects/{id}` | 删除项目（级联删除 DB 记录 + 清理本地文件） |

### 版本 `/api/projects/{id}/versions` / `/api/versions`

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/projects/{id}/versions` | 版本列表 |
| POST | `/api/projects/{id}/versions` | 创建版本 |
| GET | `/api/versions/{id}` | 版本详情（含代码制品、固件制品、所有扫描记录） |
| PUT | `/api/versions/{id}` | 更新版本名称/描述 |
| DELETE | `/api/versions/{id}` | 删除版本（级联） |

### 文件上传 `/api/versions/{id}/...`

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/versions/{id}/code/upload` | 上传代码文件（multipart，支持多文件、ZIP/TAR.GZ；追加模式） |
| DELETE | `/api/versions/{id}/code` | 删除该版本全部代码制品 |
| GET | `/api/versions/{id}/code/tree` | 获取解压后目录树（最多 5 层深度） |
| POST | `/api/versions/{id}/firmware/upload` | 上传固件文件（multipart，支持多文件） |
| DELETE | `/api/versions/{id}/firmware` | 删除该版本全部固件制品 |
| DELETE | `/api/artifacts/firmware/{id}` | 删除单个固件制品 |

### 代码扫描 `/api/code-scans`

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/code-scans?artifact_id={id}` | 某制品的扫描记录列表 |
| POST | `/api/code-scans` | 启动代码扫描（body: `{"artifact_id": N}`） |
| GET | `/api/code-scans/{id}` | 扫描详情（含全部 findings） |
| GET | `/api/code-scans/{id}/status` | 轻量状态轮询（status + progress_log，无 findings） |
| GET | `/api/code-scans/{id}/report` | 代码扫描 HTML 报告（实时从 DB 渲染） |

### 固件扫描 `/api/firmware-scans`

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/firmware-scans?artifact_id={id}` | 某制品的扫描记录列表 |
| POST | `/api/firmware-scans` | 启动固件扫描（body: `{"artifact_id": N}`） |
| GET | `/api/firmware-scans/{id}` | 扫描详情（含全部 findings） |
| GET | `/api/firmware-scans/{id}/status` | 轻量状态轮询 |
| GET | `/api/firmware-scans/{id}/report` | 固件扫描 HTML 报告 |

### MISRA 规则集 `/api/rulesets`

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/rulesets` | 规则集列表（不含 content 字段） |
| POST | `/api/rulesets` | 创建规则集（body JSON，含 content） |
| POST | `/api/rulesets/upload` | 上传规则集文件（multipart） |
| GET | `/api/rulesets/{id}` | 获取单个规则集（含 content） |
| PUT | `/api/rulesets/{id}` | 更新规则集 |
| DELETE | `/api/rulesets/{id}` | 删除规则集（内置规则集不可删除，返回 400） |

### 工具预设 `/api/tool-presets`

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/tool-presets?tool_type={type}` | 预设列表（可按 tool_type 筛选） |
| POST | `/api/tool-presets` | 创建预设 |
| GET | `/api/tool-presets/{id}` | 获取单个预设 |
| PUT | `/api/tool-presets/{id}` | 更新预设 |
| DELETE | `/api/tool-presets/{id}` | 删除预设（内置预设不可删除） |

---

## 前端页面说明

Vue Router 使用 hash 模式，SPA 由 FastAPI 的 spa_fallback 路由兜底。

| 页面文件 | 路由 | 功能说明 |
| --- | --- | --- |
| `ProjectList.vue` | `/` | 项目列表；新建、删除项目；显示各项目版本数 |
| `ProjectDetail.vue` | `/projects/:id` | 项目详情；版本管理；工具预设绑定；MISRA 规则集绑定 |
| `VersionDetail.vue` | `/versions/:id` | 版本详情；代码/固件文件上传；目录树预览；启动扫描；查看报告 |
| `RulesetManager.vue` | `/rulesets` | MISRA 规则集列表；创建、上传、编辑、删除规则集 |
| `ToolPresetManager.vue` | `/tool-presets` | 工具参数预设管理；按工具类型分组展示；创建、编辑、删除 |
| `About.vue` | `/about` | 版本号（v1.0.7）；功能特性说明；版本更新日志 |

---

## 工具预设与规则集

### 工具预设

工具预设（`tool_presets`）存储各安全工具的命令行参数，每个项目可为每种工具独立绑定一个预设。有效 `tool_type` 枚举值：

```text
cppcheck | binwalk | firmwalker | flawfinder | detect_secrets | checksec | trufflehog
```

**参数传递流程**：

1. 扫描启动时，路由从 `projects` 读取对应的 `*_preset_id`。
2. 若已绑定，从 `tool_presets.parameters` 读取参数；否则使用硬编码默认值（见下表）。
3. 将最终使用的参数**快照**写入扫描记录的 `*_params_snapshot` 字段，历史扫描参数不受后续配置修改影响。

| 工具 | 硬编码默认参数 |
| --- | --- |
| cppcheck | `--enable=warning,style,performance --std=c99 --force` |
| binwalk | `-e -M -r` |
| firmwalker | `（空）` |
| flawfinder | `--minlevel=1 --csv` |
| detect-secrets | `（空）` |
| checksec | `--output=json` |
| trufflehog | `--no-update` |

### MISRA 规则集

规则集内容为 cppcheck addon 格式（JSON 或 `.cfg`），启动代码扫描时快照至 `code_scans.misra_ruleset_snapshot`。cppcheck 运行时将此内容写入临时文件并以 `--addon=<tmpfile>` 方式加载。

系统内置一套"MISRA C 2012 (Community)"规则集（位于 `backend/data/default_misra.cfg`），标记为 `is_builtin=1`，不可删除但可查看。用户可上传自定义规则集。

---

## 扫描任务流程

### 代码扫描

```text
POST /api/code-scans  {artifact_id: N}
  → 读取 project 的工具预设绑定，获取各工具参数
  → 插入 code_scans（status=pending，快照工具参数）
  → loop.run_in_executor(run_code_scan)  ← 在线程池中异步执行
       ├── cppcheck（可选 MISRA C addon，参数来自 snapshot）
       ├── flawfinder（CSV 输出，列名统一小写处理）
       └── detect-secrets（--all-files，cwd=source_path）
  → 批量插入 code_findings
  → 更新 code_scans（status=done，各 severity 计数）
  → generate_code_report() → 缓存 HTML 到 reports/code_scan_{id}.html
```

### 固件扫描

```text
POST /api/firmware-scans  {artifact_id: N}
  → 读取 project 的工具预设绑定，获取各工具参数
  → 插入 firmware_scans（status=pending，快照工具参数）
  → loop.run_in_executor(run_firmware_scan)  ← 在线程池中异步执行
       ├── binwalk --signature [大文件加 --length=50MB]  （超时：120s）
       ├── binwalk -e 提取（文件 >30MB 时跳过，防止 OOM）
       ├── firmwalker（在提取目录上运行）
       ├── checksec（仅 ELF 文件）
       └── trufflehog filesystem://
  → 批量插入 firmware_findings
  → 更新 firmware_scans（status=done，firmware_info=<json>）
  → generate_firmware_report() → 缓存 HTML 到 reports/firmware_scan_{id}.html
```

---

## 报告接口说明

报告每次访问时**从数据库实时渲染**，不读取缓存的静态文件。

```text
GET /api/code-scans/{id}/report
  → 查询 code_scans、code_artifacts、project_versions、projects、code_findings
  → Jinja2 渲染 code_report.html（templates/code_report.html）
  → 返回 HTMLResponse
```

优点：模板修改后无需重新扫描，刷新报告页面即可看到新样式。`reports/` 目录中的 HTML 文件仅作备份，不影响在线报告显示。

---

## 配置项说明

所有配置在 `backend/config.py` 中：

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `DATA_DIR` | `/data` | 数据根目录（可通过环境变量覆盖） |
| `MAX_UPLOAD_SIZE` | 512 MB | 单文件上传大小限制 |
| `SCAN_TIMEOUT` | 600 s | 通用工具子进程超时 |
| `BINWALK_TIMEOUT` | 120 s | binwalk 专用超时 |
| `LARGE_FW_THRESHOLD` | 30 MB | 超过此大小跳过固件提取 |
| `BINWALK_SIG_LIMIT` | 50 MB | 大文件签名扫描长度限制 |

文件路径派生规则：

```text
UPLOAD_DIR  = DATA_DIR/uploads/
EXTRACT_DIR = DATA_DIR/extracts/
REPORT_DIR  = DATA_DIR/reports/
RULES_DIR   = DATA_DIR/rules/
DB_PATH     = DATA_DIR/fsc.db

代码上传：UPLOAD_DIR/code/{version_id}/{filename}
代码解压：EXTRACT_DIR/code/{version_id}/
固件上传：UPLOAD_DIR/firmware/{version_id}/{filename}
固件解压：EXTRACT_DIR/firmware/{version_id}/
报告缓存：REPORT_DIR/code_scan_{id}.html
         REPORT_DIR/firmware_scan_{id}.html
```

---

## 安全说明

- **无 shell=True** — 所有子进程调用均使用列表参数，无命令注入风险。
- **参数化 SQL** — 所有查询使用 `?` 占位符，无 SQL 注入风险。
- **解压安全** — ZIP 逐成员校验 resolved path，防止路径穿越（zip slip）；TAR 使用 Python 3.12 `filter='data'` 安全模式。
- **报告路径安全** — 报告接口仅接受整数 `scan_id`，不存在文件路径注入。
- **无认证机制** — 本工具定位为内网工具，请部署在 VPN 或私有网络内，**不要将 8080 端口直接暴露到公网**。

---

## 国际化实现

语言状态存储在 Vue 根组件的 `provide`/`inject` ref 中：

```js
// App.vue: provide(LANG_KEY, ref('zh'))
// 任意子组件: const { t, lang } = useI18n()
// t('key') 等价于 messages[lang.value][key]
```

配置文件统一使用 `.cfg` 扩展名（而非 `.txt`），以避免触发 Windows 系统的加密策略。

---

## 生产构建步骤

```bash
# 1. 构建前端
cd frontend && npm install && npm run build
# 输出 → backend/static/

# 2. 构建 Docker 镜像（同时打版本号和 latest 标签）
docker build -t fsc-scanner:1.0.7 -t fsc-scanner:latest .

# 3. 推送到私有镜像仓库
docker tag fsc-scanner:1.0.7 <registry>/fsc-scanner:1.0.7
docker push <registry>/fsc-scanner:1.0.7
```

---

## 已知限制

- 单 uvicorn worker — 并发扫描共享一个进程，大型扫描任务可能排队等待（线程池 max_workers=4）。
- 无用户认证 — 仅适合内网/VPN 环境使用。
- `trufflehog` 首次运行需要联网下载检测规则（断网环境可能较慢，建议使用 `--no-update` 预设）。
- 固件 > 30 MB 时跳过 binwalk 提取，以避免在内存受限的 Docker 环境中 OOM。
