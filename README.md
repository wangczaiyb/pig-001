# 猪增强子调控数据库系统

面向东北农业大学猪调控基因组研究的数据管理、查询与可视化平台。

项目采用 **Vue 3 + Vite + TypeScript + FastAPI + MySQL**，当前版本已打通：

> 数据文件上传 → 字段识别 → 数据校验 → 老师提交 → 管理员审核 → MySQL 事务入库 → 版本备份 → 网站实时查询 → 受控回滚

增强子、基因、多组学注释和调控网络等主要公共接口直接读取 MySQL。数据库为空时页面显示空结果；审核入库成功后，刷新网页即可查询新数据，不需要重新构建前端。

## 1. 当前项目状态

当前版本属于**可运行的第一版科研数据库系统**，适合：

- 在本机或实验室内网运行。
- 上传和维护结构化科研数据。
- 演示增强子、基因、多组学与网络查询功能。
- 继续接入正式猪参考基因组和真实科研数据。

当前版本已经提供 Docker Compose、Nginx、MySQL、生产环境变量、健康检查、空库初始化和备份恢复脚本，但尚不能直接视为已上线的公网生产系统。真实 IGV 基因组资源、异步大文件任务、学校域名与 HTTPS、监控告警及异地备份仍需在目标服务器完成，详见“尚未完善的内容”。

### 1.1 国际化与数据语言规范

- 网站公共页面、账户页面、数据管理后台、组件默认语言、SEO/社交分享元数据和 API 用户提示统一使用专业英文。
- 正式数据上传时，组织名称优先填写 `tissue_name_en`；数据说明、证据类型、版本说明和发布说明建议统一使用英文。
- `tissue_name_cn` 保留为可选的本地语言名称字段，不作为国际版网站的主显示名称。
- 历史科研数据中的自由文本不会被系统自动机翻，避免专业术语和生物学含义发生偏差；如需公开展示，应在上传前由数据负责人提供审核后的英文内容。

## 2. 已完成的工作

### 2.1 项目基础架构

- 建立 Vue 3 单页应用和 FastAPI REST API。
- 使用 MySQL 保存账户、导入任务、版本信息和科研业务数据。
- 配置 Vite 开发代理，前端通过 `/api` 访问后端。
- 提供 Visual Studio 解决方案和统一启动入口。
- 提供 Docker Compose、前后端 Dockerfile 和 Nginx 生产网关。
- 提供生产环境变量检查、健康检查、数据库初始化及备份恢复脚本。
- 提供 Swagger API 文档和健康检查接口。
- 前端已完成生产构建与 TypeScript 类型检查。

### 2.2 前端页面

- 东北农业大学科研平台风格首页。
- 增强子检索与增强子详情。
- 基因和转录本检索。
- 多组学注释查询。
- 调控网络可视化。
- IGV.js 基因组浏览器页面。
- 实时数据下载中心。
- 帮助中心。
- 用户登录、个人资料和密码修改。
- 账号管理、登录日志和操作日志。
- 数据管理中心、任务记录、错误日志、版本记录、字段模板和数据字典。
- 电脑、平板和手机端响应式布局。

### 2.3 账户与权限

- JWT 登录会话。
- bcrypt 密码哈希。
- 用户状态管理和失败登录记录。
- 登录日志及管理操作审计。
- 管理员创建、编辑、禁用、删除账号和重置密码。
- 用户维护个人资料、研究方向、单位和密码。
- 基于角色的接口与页面权限控制。

### 2.4 科研数据导入

- 支持 CSV、TSV、BED、JSON。
- BED、CSV、TSV 支持 `.gz` 压缩。
- 支持无表头 BED。
- 自动忽略 BED 中的 `#`、`track` 和 `browser` 行。
- 自动字段识别和别名匹配。
- 支持人工修改字段映射。
- 提供 CSV、TSV 和 BED 字段模板。
- 文件使用 UUID 保存，并记录原文件名、大小和 MD5。
- 默认单文件上限为 200MB，可在环境变量中调整。

### 2.5 数据校验

- 必填字段及空值校验。
- 整数、浮点数和字段长度校验。
- 染色体坐标校验。
- 枚举值校验。
- 文件内主键或自然唯一键重复校验。
- 追加模式下的数据库重复记录校验。
- 外键和依赖记录校验。
- 按组织分批时，逐行核对 `tissue_id` 与所选组织范围，防止不同组织数据混入。
- 错误行持久化。
- 前端错误预览和 CSV 错误报告下载。

### 2.6 正式入库与版本控制

- 所有目标表和字段使用代码白名单。
- 支持追加、更新或插入、局部覆盖和全量替换。
- 正式写入使用单个 MySQL 事务。
- 任意数据库约束错误会回滚整次导入。
- 自动统计新增、更新、删除、跳过和错误数量。
- 导入前生成 gzip JSON 备份。
- 数据库保存备份 SHA256。
- 支持超级管理员回滚最新活动版本。
- 回滚会保护原有父记录和关联子表。
- 回滚本身也会生成审计版本。

### 2.7 实时查询与下载

- 首页核心统计读取 MySQL。
- 增强子、基因、注释和网络查询读取 MySQL。
- 导入成功后网站立即读取新版本。
- 下载中心根据当前数据库实时生成 BED、TSV、CSV 或 JSON。
- API 返回 `data_status: mysql-live`，用于区分实时业务数据。

## 3. 系统工作流程

```mermaid
flowchart LR
    A[下载字段模板] --> B[上传 BED/CSV/TSV/JSON]
    B --> C[自动识别与字段映射]
    C --> D[格式、坐标、唯一键和外键校验]
    D -->|失败| E[错误预览与报告下载]
    D -->|通过| F[老师提交审核]
    F --> G[管理员确认入库]
    G --> H[事务写入 MySQL]
    H --> I[生成备份与版本记录]
    I --> J[网站查询和下载实时更新]
    I --> K[受控版本回滚]
```

## 4. 主要功能模块

| 模块 | 已完成内容 | 数据来源 |
|---|---|---|
| 首页 | 科研平台介绍、入口、实时核心统计、组织图谱 | MySQL + 页面说明内容 |
| 增强子 | 关键词、染色体、坐标、组织筛选及详情 | MySQL |
| 基因/转录本 | 基因检索、位置、表达与关联增强子 | MySQL |
| 多组学 | CpG、SNP、TE、TFBS、eQTL 等注释 | MySQL |
| 调控网络 | 节点、边、邻居关系和可视化 | MySQL |
| 基因组浏览器 | IGV.js、轨道控制、坐标跳转、自定义轨道 | 当前为演示参考和演示轨道 |
| 数据下载 | BED、TSV、CSV、JSON 实时导出 | MySQL |
| 账户系统 | 登录、资料、密码、账号和角色维护 | MySQL |
| 审计 | 登录日志和管理操作日志 | MySQL |
| 数据管理 | 上传、映射、校验、审核、入库、备份、版本和回滚 | MySQL + 本地文件 |

## 5. 技术栈

### 前端

- Vue 3
- Vite
- TypeScript
- Vue Router
- Pinia
- Element Plus
- ECharts
- Cytoscape.js
- IGV.js
- Sass

### 后端

- Python
- FastAPI
- Uvicorn
- SQLAlchemy
- PyMySQL
- Pydantic
- python-jose
- passlib + bcrypt

### 数据与文件

- MySQL
- UTF-8 / utf8mb4
- 本地上传文件目录
- gzip JSON 版本备份

### 部署

- Docker Engine
- Docker Compose
- Nginx
- MySQL 持久化卷
- 容器健康检查

## 6. 支持的数据类型

当前共配置 18 类导入类型，覆盖现有 24 张科研业务表：

1. 增强子基础信息。
2. 增强子表观组学。
3. 增强子 eRNA。
4. 增强子组织特异性。
5. 基因与转录本。
6. 增强子与转录本关联。
7. CpG 注释。
8. SNP 注释。
9. 转座元件注释。
10. 超级增强子。
11. 转录因子结合位点。
12. eQTL。
13. 组织字典。
14. 样本与表达。
15. 样本峰。
16. miRNA 靶标。
17. 网络节点。
18. 网络边。

字段模板、校验规则和正式写入白名单统一定义在：

```text
backend/app/services/data_import_specs.py
```

上传文件不能指定任意数据库表名或任意列名。

## 7. 推荐导入顺序

为满足外键依赖，建议按以下顺序上传正式数据：

1. 组织字典。
2. 增强子基础、基因与转录本、样本。
3. 增强子表观组学、eRNA、组织特异性、样本峰、表达数据。
4. CpG、SNP、转座元件、超级增强子、TFBS、eQTL、miRNA、增强子—转录本关联。
5. 网络节点。
6. 网络边。

外键值不存在时，校验会失败，不会进入正式审核阶段。

### 7.1 按组织分批上传

正式数据可以按组织逐批上传。建议为每个组织分配长期不变的 `tissue_id`，例如 `TIS001`、`TIS002`，不要把中文名或临时文件名当作组织主键。

推荐流程：

1. 先用“组织字典数据”一次性建立全部组织及 `tissue_id`。
2. 增强子、基因、转录本等不依赖组织的基础数据只导入一次。
3. eRNA、超级增强子、eQTL、样本与表达、网络节点和网络边可以选择“指定组织”分批上传。
4. 选择“指定组织”后，范围值填写该批次唯一的 `tissue_id`；文件中的每一行也必须包含同样的 `tissue_id`。系统会逐行检查，不一致时拒绝提交审核。
5. 同一组织第一次导入可使用 `append`；重新生成该组织整批数据时，优先使用 `replace_scope`，系统会先备份再只替换该组织。
6. 样本峰表本身通过 `srr_id` 关联样本组织，因此先导入“样本与表达”，再按样本上传峰文件。
7. “增强子组织特异性”保存跨组织汇总字段 `active_tissues` 和 TSI，建议所有组织数据就绪后再生成和导入。

推荐做到“一个文件 = 一种数据类型 + 一个组织 + 一个参考基因组版本”，文件名可使用：

```text
{data_type}__{tissue_id}__{assembly}__{YYYYMMDD}.bed.gz
```

例如：

```text
enhancer_erna__TIS001__Sscrofa11.1__20260730.bed.gz
```

不包含 `tissue_id` 的基础注释类数据仍按全局批次上传，不要人为复制成多个组织版本。

## 8. 更新方式

| 更新方式 | 说明 | 权限及确认 |
|---|---|---|
| `append` | 只追加新记录；重复唯一键会拒绝导入 | 管理员确认 |
| `upsert` | 按主键或自然唯一键更新，否则插入 | 管理员确认 |
| `replace_scope` | 备份后替换指定组织、染色体或其他明确范围 | `REPLACE:任务ID` |
| `full_replace` | 备份后全量替换该类数据 | 仅超级管理员；`FULL_REPLACE:任务ID` |
| 回滚 | 恢复最新活动版本导入前的数据 | 仅超级管理员；`ROLLBACK:版本ID` |

为降低跨版本外键风险，当前只允许回滚全站最新的活动版本。

## 9. 用户角色

| 角色 | 权限 |
|---|---|
| `super_admin` | 全部管理功能、全量替换、版本回滚 |
| `admin` | 审核入库、账号管理、任务和版本查看 |
| `teacher` | 上传、映射、校验、预览、错误报告、提交审核 |
| `student` | 登录后使用公共科研查询和个人资料 |
| `visitor` | 公共查询 |

默认超级管理员：

```text
用户名：admin
初始密码：Admin@123456
```

首次登录后必须修改默认密码。

## 10. 本机运行

Render 默认使用根目录 `render.yaml` 的免费演示模式，网页、API 和临时数据库在同一服务中运行。
休眠或重启会清空数据；长期保存数据的付费配置另存于 `deploy/render.persistent.yaml`。
部署方式、限制与管理员登录说明见 `deploy/RENDER.txt`。

### 10.1 推荐环境

- Windows 10/11。
- Visual Studio 2022。
- Python 3.10 或更高版本。
- Node.js 18 或更高版本。
- MySQL 8.0。

### 10.2 配置环境变量

复制：

```text
backend/.env.example
```

为：

```text
backend/.env
```

填写：

```dotenv
DATABASE_HOST=localhost
DATABASE_PORT=3306
DATABASE_USER=root
DATABASE_PASSWORD=你的MySQL密码
DATABASE_NAME=pig_enhancer_db

SECRET_KEY=请替换为足够长的随机字符串
ACCESS_TOKEN_EXPIRE_MINUTES=1440
DATA_IMPORT_MAX_MB=200
```

不要将真实 MySQL 密码和生产 `SECRET_KEY` 提交到代码仓库。

### 10.3 数据库准备

当前开发电脑已经具备科研业务表，可以直接运行。仓库中的 `backend/sql/business_schema.sql` 是从当前数据库导出的仅结构快照，不包含科研数据。

在一台全新的电脑或空 MySQL 实例上部署时，需要：

1. 创建 `pig_enhancer_db` 数据库，字符集使用 `utf8mb4`。
2. 执行 `backend/sql/business_schema.sql`，创建24张科研业务表。
3. 执行 `backend/sql/auth_schema.sql`。
4. 执行数据管理初始化和默认管理员初始化。

```powershell
cd backend
python scripts/init_data_management.py
python scripts/init_admin.py
```

Docker 生产初始化会按照“业务表 → 账户表 → 数据管理表和模板 → 管理员”的顺序自动执行。业务表结构发生正式变更后，应重新审查并更新结构快照；长期维护建议引入 Alembic 等版本化数据库迁移工具。

### 10.4 安装依赖

后端：

```powershell
cd backend
pip install -r requirements.txt
```

前端：

```powershell
cd frontend
npm.cmd install
```

### 10.5 使用 Visual Studio

1. 双击根目录的 `PigEnhancerDB.sln`。
2. 在“解决方案资源管理器”查看 `frontend`、`backend` 和全部源代码。
3. 按 `F5` 调试，或按 `Ctrl+F5` 直接运行。
4. Visual Studio 会启动 FastAPI 和 Vite，并自动打开浏览器。

也可以双击：

```text
启动网站.bat
```

默认地址：

- 网站：<http://localhost:5173>
- API 文档：<http://localhost:8000/docs>
- 健康检查：<http://localhost:8000/health>

### 10.6 Docker 生产部署准备

部署文件：

```text
compose.prod.yml
.env.production.example
backend/Dockerfile
frontend/Dockerfile
frontend/nginx.conf
deploy/
```

服务器部署手册见：

```text
deploy/README.md
```

部署前复制并填写：

```sh
cp .env.production.example .env.production
python3 deploy/preflight.py
```

生产 Compose 不把 MySQL 和 FastAPI 端口暴露到公网，只暴露 Nginx。HTTPS 由学校网关或目标服务器反向代理终止。

## 11. 数据管理中心使用方法

地址：<http://localhost:5173/admin/data>

标准操作：

1. 进入“字段模板”，选择数据类型。
2. 下载对应 CSV、TSV 或 BED 模板。
3. 返回“数据导入”，选择更新方式和范围。
4. 上传正式数据文件。
5. 核对自动字段映射；无用列保持未映射。
6. 点击“保存映射并校验”。
7. 如有错误，查看错误预览或下载 CSV 错误报告。
8. 校验通过后，由老师提交审核。
9. 管理员检查任务、范围和预览数据。
10. 管理员确认正式入库。
11. 入库成功后，公共查询和下载页面立即读取新版本。

### 文件要求

- CSV、TSV、BED、JSON 使用 UTF-8。
- JSON 顶层为对象数组，或包含 `items` / `data` 数组。
- BED 可无表头。
- BED 至少应包含染色体、起始坐标和终止坐标。
- `.gz` 只支持 BED、CSV 和 TSV。
- 超大文件建议在上传前按染色体或组织拆分。

## 12. 主要 API

### 系统

- `GET /`
- `GET /health`
- `GET /docs`

### 科研数据

- `GET /api/statistics`
- `GET /api/enhancers`
- `GET /api/enhancers/{enhancer_id}`
- `GET /api/genes`
- `GET /api/genes/{gene_id}`
- `GET /api/annotations`
- `GET /api/network`
- `GET /api/downloads`
- `GET /api/downloads/{dataset_key}`

### 账户

- `/api/auth/*`
- `/api/profile/*`
- `/api/users/*`

### 数据管理

- `/api/admin/data/types`
- `/api/admin/data/templates`
- `/api/admin/data/upload`
- `/api/admin/data/jobs`
- `/api/admin/data/versions`
- `/api/admin/data/dictionary`

完整请求参数和响应结构以 Swagger 文档为准。

## 13. 项目结构

```text
pig-enhancer-db/
├── frontend/
│   ├── public/mock_tracks/          # 当前 IGV 演示轨道
│   └── src/
│       ├── api/                     # 前端 API 封装
│       ├── assets/                  # 页面图片
│       ├── components/              # 通用组件和 IGV 组件
│       ├── layouts/                 # 页面布局
│       ├── mock/                    # IGV 与少量界面演示内容
│       ├── router/                  # 路由和页面权限
│       ├── stores/                  # Pinia 登录状态
│       ├── styles/                  # 东农绿色视觉主题
│       └── views/                   # 公开页面、账户页和管理后台
├── backend/
│   ├── app/
│   │   ├── api/                     # FastAPI 路由
│   │   ├── core/                    # 配置和安全
│   │   ├── db/                      # SQLAlchemy 模型与数据库连接
│   │   ├── schemas/                 # 请求和响应模型
│   │   └── services/                # 校验、写入、备份和回滚
│   ├── scripts/
│   │   ├── init_admin.py
│   │   ├── init_data_management.py
│   │   └── smoke_test_data_management.py
│   ├── sql/
│   │   ├── auth_schema.sql
│   │   └── data_management_schema.sql
│   ├── uploads/
│   │   ├── imports/                 # 上传原文件
│   │   └── backups/                 # 版本备份
│   └── requirements.txt
├── PigEnhancerDB.sln                # Visual Studio 解决方案
├── PigEnhancerDB.pyproj
├── vs_start.py                      # VS 统一启动入口
├── 启动网站.bat
└── 关闭网站.bat
```

## 14. 测试与验证

### 数据管理全链路测试

```powershell
cd backend
python scripts/smoke_test_data_management.py
```

测试内容包括：

- 临时老师和学生账号。
- 权限限制。
- 无表头 BED 上传。
- 字段映射。
- 数据校验。
- 管理员正式入库。
- 公共 MySQL 查询。
- 更新已有增强子。
- 关联子表保护。
- 版本备份和回滚。
- 非法坐标和重复记录。
- 测试数据、任务和文件自动清理。

成功标志：

```text
DATA_MANAGEMENT_SMOKE_TEST_OK
```

### 前端构建

```powershell
cd frontend
npm.cmd run build
```

该命令会执行 Vue TypeScript 检查和 Vite 生产构建。

## 15. 尚未完善的内容

### 15.1 必须优先完成

1. **正式科研数据**
   - 当前数据库处于等待正式数据导入的状态。
   - 正式数据的来源、版本、质控标准、许可和引用信息需要项目组确认。

2. **真实猪基因组浏览器资源**
   - IGV.js 当前使用 Human GRCh38 和演示 BED 轨道。
   - 需要替换为 Sus_scrofa_11.1 FASTA、`.fai`、基因注释以及正式 BED、GFF、VCF、bigWig 等轨道。
   - 文件服务需要支持 HTTP Range 请求；部分格式需要配套索引。

3. **目标服务器生产配置**
   - Docker、Compose、Nginx、生产跨域和健康检查配置已经提供。
   - 学校域名、HTTPS 证书、防火墙、监控告警和外部反向代理仍需在目标服务器配置。
   - 当前开发电脑未安装 Docker，因此容器文件尚未在本机完成真实镜像构建验证。

4. **正式数据库迁移**
   - 已提供24张科研业务表的空库结构快照。
   - 结构快照不是完整的版本化迁移历史。
   - 后续表结构变更建议使用 Alembic 或同类迁移工具管理。

### 15.2 大数据与可靠性

1. 校验过程会把解析后的行保存在内存中；不适合超大型文件。
2. 导入任务当前在 HTTP 请求中同步执行，没有 Celery、Redis 或其他后台任务队列。
3. 尚未支持断点续传、分片上传、暂停恢复和实时百分比进度。
4. 上传原文件和备份保存在本地磁盘，没有对象存储和自动生命周期清理。
5. 备份没有复制到异地存储，尚未形成完整灾难恢复方案。
6. 当前只允许回滚最新活动版本，暂不支持任意历史版本恢复。
7. 最多持久保存 20,000 条详细错误；更大错误集需要汇总或分批输出方案。
8. 尚未完成大规模数据压力测试、并发测试和长时间稳定性测试。

### 15.3 账户功能

- 没有用户自主注册。
- 没有邮件验证码和忘记密码邮件。
- 没有双因素认证。
- 没有东北农业大学统一身份认证或单点登录。
- 没有细化到每一种数据类型和组织范围的权限策略。

### 15.4 页面与科研功能

- 首页组织柱状图、公告和部分说明内容仍为静态展示内容。
- IGV 搜索索引和轨道列表仍为演示数据。
- 正式学校校徽、标准字体文件和品牌授权素材尚未接入；当前使用 NEAU 文字识别标记。
- 帮助页联系邮箱 `perdb@example.edu.cn` 是占位地址。
- 数据集 DOI、引用格式、许可协议和正式版本发布页尚未确定。
- 网络页面尚未提供社区发现、路径分析、富集分析和结果导出等高级功能。
- 尚未提供科研数据在线比较、批量坐标查询和分析任务保存。

### 15.5 工程质量

- 当前主要依赖一套真实 MySQL 冒烟测试。
- 尚未建立完整的后端单元测试、前端组件测试和浏览器端 E2E 测试。
- 尚未配置自动代码检查、自动测试和发布流水线。
- 大型前端依赖会产生构建分块体积提示，后续可进一步进行懒加载和拆包优化。

## 16. 建议的后续顺序

1. 由数据库负责人审查 `business_schema.sql`，并建立版本化迁移基线。
2. 补充正式数据来源、字段说明、许可、引用和版本规范。
3. 准备 Sus_scrofa_11.1 参考基因组、索引和正式 IGV 轨道。
4. 用小批正式数据完成首次导入和人工核验。
5. 增加异步任务队列和超大文件分批处理。
6. 增加对象存储、备份保留策略和异地恢复演练。
7. 完成单元测试、E2E 测试、性能测试和安全测试。
8. 在目标服务器验证 Docker 镜像，配置正式域名、HTTPS、反向代理和部署监控。
9. 接入学校统一身份认证和正式校徽素材。
10. 发布正式数据版本和引用说明。

## 17. 安全注意事项

- 不要在 Git、截图或公开文档中泄露 `backend/.env`。
- 正式环境必须替换默认管理员密码。
- 正式环境必须替换默认 `SECRET_KEY`。
- MySQL 账号应使用最小权限，避免直接使用 root。
- 生产环境应关闭或限制 Swagger 文档访问。
- 上传目录和备份目录应限制系统权限。
- 正式删除或全量替换前应再次确认异地备份可恢复。

## 18. 版本说明

当前文档对应：

```text
Pig Enhancer Regulatory Database v1.0
更新日期：2026-07-30
```

当前版本的重点是完成数据维护闭环、科研查询原型和标准容器化部署准备。正式发布前，应优先完成业务结构审查、正式数据、猪参考基因组、目标服务器验证和学校网络配置。
