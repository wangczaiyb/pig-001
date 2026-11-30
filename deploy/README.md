# 生产部署手册

本目录用于把猪增强子调控数据库部署到标准 Linux 服务器。

当前部署形态：

```text
用户浏览器
    │ HTTPS
学校网关 / 主机反向代理
    │ HTTP_PORT（默认 8080）
Nginx 前端容器
    ├── Vue 静态页面
    └── /api、/health → FastAPI
                           │
                           └── MySQL 8.4
```

MySQL 和 FastAPI 不映射到宿主机公网端口。外部只能访问 Nginx。

## 1. 服务器要求

- 推荐 Ubuntu 22.04/24.04 或同等 Linux 发行版。
- Docker Engine。
- Docker Compose v2。
- 至少 4GB 内存；正式大数据环境建议 8GB 以上。
- 足够保存 MySQL、上传原文件、版本备份和运维备份的磁盘。
- 已备案或学校分配的域名。
- HTTPS 证书或学校统一反向代理。

## 2. 准备生产环境变量

```sh
cp .env.production.example .env.production
```

必须修改：

- `APP_DOMAIN`
- `MYSQL_PASSWORD`
- `MYSQL_ROOT_PASSWORD`
- `APP_SECRET_KEY`
- `ADMIN_PASSWORD`

生成随机密钥示例：

```sh
openssl rand -hex 48
```

`.env.production` 已加入 `.gitignore`，不得上传到 Git、网盘公开目录或聊天记录。

## 3. 部署前检查

```sh
python3 deploy/preflight.py
```

成功标志：

```text
DEPLOYMENT_PREFLIGHT_OK
```

检查内容：

- 生产环境变量是否齐全。
- 密码和密钥是否仍为占位值。
- 业务表结构快照是否包含24张表。
- Dockerfile、Nginx 和 Compose 文件是否齐全。

## 4. 首次启动

```sh
chmod +x deploy/*.sh
sh deploy/deploy.sh
```

首次启动会自动：

1. 创建 MySQL 数据卷。
2. 创建24张科研业务表。
3. 创建账户和权限表。
4. 创建数据管理、版本和备份元数据表。
5. 同步18类字段模板和数据字典。
6. 创建生产管理员。
7. 构建并启动 FastAPI 和 Vue/Nginx。

检查：

```sh
docker compose --env-file .env.production -f compose.prod.yml ps
curl http://127.0.0.1:8080/health/ready
```

预期：

```json
{"status":"ok","database":"mysql-live","data_import":"transactional"}
```

## 5. HTTPS 和域名

Compose 默认暴露：

```text
宿主机 HTTP_PORT → Nginx 容器 80
```

推荐由学校已有 Nginx、负载均衡器或云平台网关终止 HTTPS，再转发到：

```text
http://127.0.0.1:HTTP_PORT
```

生产环境只开放：

- 80：可选，仅用于跳转 HTTPS。
- 443：网站正式入口。
- SSH 管理端口：仅限可信来源。

不要开放：

- MySQL 3306。
- FastAPI 8000。

## 6. 日志和状态

```sh
docker compose --env-file .env.production -f compose.prod.yml ps
docker compose --env-file .env.production -f compose.prod.yml logs -f web
docker compose --env-file .env.production -f compose.prod.yml logs -f backend
docker compose --env-file .env.production -f compose.prod.yml logs -f db
```

容器日志默认限制为单文件20MB、最多5个文件，防止无限占用磁盘。

## 7. 数据备份

```sh
sh deploy/backup.sh
```

备份内容：

- MySQL 全库逻辑备份。
- 上传原文件。
- 版本 gzip 备份。
- SHA256 校验文件。

保存位置：

```text
deploy/backups/YYYYMMDD_HHMMSS/
```

脚本默认删除30天前的本机备份。正式环境必须把备份同步到另一台服务器或对象存储。

正式数据按组织分批上传时，应在每个组织首次批量导入前执行一次运维备份，并在管理员审核记录中保留 `tissue_id`、数据版本、参考基因组版本和来源说明。系统内“局部覆盖”会生成任务级版本备份，但不能代替全库和上传文件的异地备份。

## 8. 数据恢复

恢复前：

1. 停止数据上传。
2. 再做一次当前状态备份。
3. 确认目标备份的日期和 SHA256。
4. 确认恢复操作已获得管理员授权。

```sh
sh deploy/restore.sh deploy/backups/时间目录 --confirm-restore
```

恢复后必须检查：

- `/health/ready`
- 管理员登录。
- 增强子查询。
- 数据版本列表。
- 上传文件和备份文件。
- 随机抽查科研记录。

## 9. 版本升级

建议步骤：

```sh
sh deploy/backup.sh
python3 deploy/preflight.py
docker compose --env-file .env.production -f compose.prod.yml up -d --build
docker compose --env-file .env.production -f compose.prod.yml ps
```

每次升级前应保留：

- 上一个代码发布包。
- 上一个容器镜像标签。
- 升级前数据库和文件备份。
- 变更说明和人工验收记录。

## 10. 生产检查清单

- [ ] 正式域名已解析。
- [ ] HTTPS 有效且 HTTP 自动跳转 HTTPS。
- [ ] `.env.production` 没有占位值。
- [ ] 管理员默认密码已替换。
- [ ] MySQL 未暴露到公网。
- [ ] FastAPI 未直接暴露到公网。
- [ ] 学校防火墙和访问策略已配置。
- [ ] 24张业务表结构已由数据库负责人审查。
- [ ] 正式数据来源、许可和引用方式已确认。
- [ ] 已建立稳定的组织字典；每个组织有唯一且长期不变的 `tissue_id`。
- [ ] 已用至少两个组织测试逐行范围一致性校验和单组织局部覆盖。
- [ ] 备份已同步到异地位置。
- [ ] 已执行恢复演练。
- [ ] 已执行上传、查询、下载和回滚验收。
- [ ] 已替换真实猪参考基因组和 IGV 轨道，或明确标注演示状态。
- [ ] 已替换帮助页占位邮箱。
- [ ] 已配置监控和告警。

## 11. 当前边界

- 容器配置已经准备好，但当前开发电脑未安装 Docker，因此不能在本机完成实际镜像构建验证。
- HTTPS 证书和学校域名需要在目标服务器或学校网关配置。
- 数据库初始化采用结构快照，后续仍应引入正式的版本化迁移工具。
- 大型数据导入仍为同步任务，建议上线大量正式数据前加入后台任务队列。
