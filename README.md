# FSC Scanner

> 面向汽车行业 ISO/SAE 21434 合规的固件和源代码安全扫描平台  
> An open-source security scanning platform for automotive cybersecurity compliance (ISO/SAE 21434)

[![Version](https://img.shields.io/badge/version-1.0.7-blue.svg)](#版本历史--changelog)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker)](https://www.docker.com/)

---

## 概述 / Overview

FSC Scanner 是一个自托管的 Docker 安全分析工具，专为致力于 ISO/SAE 21434 合规的中小型汽车供应商和开发团队设计。  
通过简洁的 Web 界面提供**源代码静态分析**（支持 MISRA C 2012）和**固件安全扫描**，数据完全在本地，无需联网。

FSC Scanner is a self-hosted, Docker-based security analysis tool for automotive suppliers and development teams working toward ISO/SAE 21434 compliance.  
It provides **source code static analysis** (with MISRA C 2012 support) and **firmware security scanning** through a clean web interface — no cloud, all data stays local.

---

## 界面预览 / Screenshots

### 主页 / Dashboard

![主页](picture/main.png)

### 源代码安全静态分析报告 / Code Analysis Report

![源码报告](picture/source.png)

### 固件安全分析报告 / Firmware Analysis Report

![固件报告](picture/firm.png)

---

## 功能特性 / Features

| 功能 / Feature | 说明 / Description |
| --- | --- |
| 项目与版本管理 / Project Management | 按项目和版本组织扫描数据 |
| 源代码静态分析 / Code Static Analysis | cppcheck + MISRA C 2012 + flawfinder + detect-secrets |
| 固件安全扫描 / Firmware Analysis | binwalk + firmwalker + checksec + trufflehog |
| 正式审计报告 / Formal Audit Reports | HTML 报告，文档样式，可打印，含风险摘要表格 |
| 工具预设管理 / Tool Presets | 每个项目独立配置扫描参数 |
| MISRA 规则集管理 / MISRA Rulesets | 可上传和编辑自定义 MISRA C 规则集 |
| 多文件批量上传 / Batch Upload | 代码和固件均支持多文件/目录批量上传 |
| 单容器部署 / Single Container | 一个 Docker 容器，一个 Volume 挂载，零外部依赖 |
| 完全自托管 / Privacy First | 100% 本地运行，数据不离开您的环境 |

---

## 快速开始 / Quick Start

### 前置条件 / Prerequisites

- Docker Desktop (Windows/macOS) 或 Docker Engine (Linux)
- 推荐 4 GB 可用内存 / 4 GB RAM recommended

### Windows

```bat
scripts\win\build.bat
scripts\win\run.bat
```

访问 / Open: **<http://localhost:8080>**

### Linux / macOS

```bash
chmod +x scripts/linux/*.sh
./scripts/linux/build.sh
./scripts/linux/run.sh
```

访问 / Open: **<http://localhost:8080>**

自定义端口 / Custom port:

```bash
PORT=9090 ./scripts/linux/run.sh
```

---

## 使用流程 / Workflow

```text
创建项目 → 添加版本 → 上传源代码或固件 → 开始扫描 → 查看报告
```

1. **创建项目** — 在项目列表页点击「新建项目」，填写项目名称
2. **添加版本** — 进入项目后添加版本号（如 v1.0.0）
3. **上传文件** — 代码：`.c .h .cpp .zip .tar.gz`；固件：`.bin .elf .hex .srec .axf`
4. **开始扫描** — 点击「开始代码扫描」或「开始固件扫描」，实时查看扫描日志
5. **查看报告** — 扫描完成后点击「查看报告」，获取正式 HTML 审计报告（可打印/保存）

---

## 数据持久化 / Data Persistence

所有数据保存在 Docker Volume 挂载目录 `/data` 中：

```text
/data/
├── fsc.db            # SQLite 数据库（项目、扫描记录、发现项）
├── uploads/          # 上传的源代码和固件原始文件
├── extracts/         # 解压/提取后的文件目录
├── reports/          # 生成的 HTML 扫描报告缓存
└── rules/            # 自定义 MISRA 规则集文件
```

删除或重建容器不会丢失数据，只要 Volume 目录不变。

---

## 版本历史 / Changelog

| 版本 | 主要更新 |
| --- | --- |
| **v1.0.7** | 多项 Bug 修复（面包屑、重复 toast、disabled 文字）；删除保护；固件报告样式对齐代码报告；TECHNICAL.md 完善 |
| v1.0.6 | 报告重设计（正式审计文档风格）；项目删除同步清理本地文件；zip slip 安全修复 |
| v1.0.5 | 大固件扫描优化（--length 限制 + 独立超时）；代码上传增量模式；固件多文件批量上传 |
| v1.0.4 | 多固件独立扫描；全部扫描按钮；实时进度日志 |
| v1.0.3 | 修复 flawfinder CSV 列名 Bug；修复 detect-secrets 目录扫描 Bug |
| v1.0.2 | 中英文双语界面；报告按严重性/工具过滤 |
| v1.0.1 | 多文件批量上传；实时扫描进度日志；文件目录树 |
| v1.0.0 | 初始发布：项目管理、代码扫描、固件扫描、HTML 报告、Docker 部署 |

详细技术文档见 [TECHNICAL.md](TECHNICAL.md)

---

## 集成工具 / Integrated Tools

| 工具 | 用途 |
| --- | --- |
| `cppcheck` | C/C++ 代码静态分析，支持 MISRA C 2012 addon |
| `flawfinder` | 危险 C/C++ 函数调用检测（CWE 映射） |
| `detect-secrets` | 源码硬编码凭据与密钥检测 |
| `binwalk` | 固件签名识别与文件系统提取 |
| `firmwalker` | 提取目录中的敏感数据（密码/密钥/证书） |
| `checksec` | ELF 二进制安全加固检查（NX/PIE/RELRO/Canary） |
| `trufflehog` | 深度凭据与密钥泄漏扫描 |

---

## 联系作者 / Author

汽车网络安全工程师 · ISO/SAE 21434 从业者  
Blog: [cstriker1407.blog.csdn.net](https://cstriker1407.blog.csdn.net/)

---

## 许可证 / License

MIT License — 本工具集成的开源扫描器（cppcheck、flawfinder、binwalk 等）各自遵循其原始开源协议。
