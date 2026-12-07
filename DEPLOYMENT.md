# 云服务器部署说明

## 当前环境检查结果

部署目标：

```text
主机：211.101.247.7
系统：Debian 12
容器：Docker
旧项目目录：/opt/ozon-platform
```

云端正在运行的旧服务：

```text
ozon-first_frontend_1   0.0.0.0:3000 -> 80
ozon-first_backend_1    0.0.0.0:8000 -> 8000
ozon-data_mysql_1       MySQL 8.4，未向公网发布端口
ozon-data_redis_1       Redis 7.4，未向公网发布端口
```

云端数据库现状：

```text
hry_site.leads              表存在，0 条记录，旧表结构
ozon_partner_site           数据库存在，但没有 leads 表
ozon-data_mysql_data        旧 MySQL 持久化卷
ozon-data_redis_data        旧 Redis 持久化卷
```

本地数据库现状：

```text
127.0.0.1:3306              MySQL 正常
hry_site.leads              已升级为统一表结构，0 条记录
127.0.0.1:6379              Redis 正常
```

结论：当前没有需要迁移的客户线索。新项目可以使用自己的 MySQL 数据卷；旧卷
`ozon-data_mysql_data` 和 `ozon-data_redis_data` 应继续保留作为回滚备份。

## 上传包

项目包不包含以下敏感或可再生内容：

```text
.env
node_modules
dist
artifacts
__pycache__
.pytest_cache
.idea
```

## 上传步骤

在本地执行：

```bash
scp /Users/linhao_wang/工作/ozon-manager-project-20261202.tar.gz \
  root@211.101.247.7:/opt/

scp /Users/linhao_wang/工作/ozon-manager-production.env \
  root@211.101.247.7:/opt/ozon-manager-production.env
```

在云服务器执行：

```bash
mkdir -p /opt/ozon-manager
tar -xzf /opt/ozon-manager-project-20261202.tar.gz \
  -C /opt/ozon-manager --strip-components=1

mv /opt/ozon-manager-production.env /opt/ozon-manager/.env
chmod 600 /opt/ozon-manager/.env
```

停止占用 3000 和 8000 的旧应用容器，但保留 MySQL、Redis 数据容器：

```bash
docker-compose -p ozon-first \
  -f /opt/ozon-platform/docker-compose.first.yml \
  --env-file /opt/ozon-platform/.env \
  down
```

部署新项目：

```bash
cd /opt/ozon-manager
docker-compose -p ozon-manager up --build -d
docker-compose -p ozon-manager ps
```

公网入口由 `gateway` 容器提供：

```text
80  -> frontend:80（HTTP 直接访问）
443 -> frontend:80
3000/8000 仅绑定 127.0.0.1，用于本机排查
```

域名必须从 CDN CNAME 改为：

```text
ozon.fengcv.cn A 211.101.247.7
```

直接使用 HTTP 时只需放行 TCP 80；需要 HTTPS 时再放行 TCP 443。证书续期使用
`/var/www/certbot` 作为 ACME Webroot。

当前部署要求 HTTP 直接访问并允许后台登录，因此 `.env` 中
`ADMIN_COOKIE_SECURE=false`。恢复 HTTPS 后应立即改回 `true`。

用户工作台使用邮箱验证码注册和登录。正式启用前需要配置 SMTP，并将
`EMAIL_DELIVERY_MODE` 改为 `smtp`。完整变量见 `.env.example` 和
`WORKBENCH_FEATURE_ANALYSIS.md`。用户登录入口为 `/workbench/`。

百度 oCPC 回传默认关闭。拿到推广后台的 TOKEN 和转化类型编码后，在 `.env` 中配置：

```env
BAIDU_OCPC_ENABLED=true
BAIDU_OCPC_TOKEN=...
BAIDU_OCPC_FORM_TYPE=...
BAIDU_OCPC_VALID_TYPE=...
BAIDU_OCPC_DEAL_TYPE=...
```

修改后只需重建后端：

```bash
docker-compose -p ozon-manager up -d --no-deps --force-recreate backend
```

隐私政策中的运营主体已配置为“青岛花若印贸易有限公司”，联系邮箱为
`3366948@qq.com`，联系电话为 `15265252913`。备案编号等信息在构建前端时注入。修改 `.env` 后需要重建
前端，不能只重启容器：

```bash
docker-compose -p ozon-manager up -d --build frontend gateway
```

## 验证

```bash
curl -I http://127.0.0.1:3000/promo/
curl -I http://127.0.0.1:3000/recruit/
curl -I http://127.0.0.1:3000/ops/
curl http://127.0.0.1:8000/api/health
```

预期：

```text
/promo/       200
/recruit/     200
/ops/         200
根路径 /       302 -> /promo/
/api/health   status=ok
```

腾讯云 CDN 的源站端口应继续指向云服务器 `3000`。`/api` 请求由前端 Nginx
反向代理到后端 `8000`，后端端口不需要直接暴露给公网。
