# Ozon管家统一业务平台

项目将 Ozon管家推广与 Ozon管家招商合并到一个代码库中，同时提供一套共享的客户线索后台。

## 页面入口

- `/promo/`：Ozon管家推广 AI ERP 独立站
- `/recruit/`：Ozon管家招商 Agent 招商站
- `/ops/`：统一客户线索后台（不在公开页面展示入口）
- `/privacy/`：隐私政策与合规说明
- `/docs`：FastAPI 接口文档

两个站点保留各自的视觉、关键词落地页和表单，提交数据统一进入 `leads` 表并通过
`site` 字段区分来源。

两个版本的“企业微信”浮层默认共用
`frontend/public/wecom-qr.png`。如需更换二维码，直接替换该文件即可；也可以通过
`VITE_WECOM_QR_URL` 指定其他地址。

## 技术栈

- 前端：Vue 3、React 19、Vite、TypeScript
- 后台：React 19
- 后端：FastAPI、SQLAlchemy Async
- 数据库：MySQL 8.4
- 缓存和限流：Redis 7.4
- 部署：Docker Compose、Nginx

## 本地启动

```bash
cd /Users/linhao_wang/工作/Ozon管家项目
cp .env.example .env
docker compose up --build -d
```

访问：

- Ozon管家推广：<http://localhost:3000/promo/>
- Ozon管家招商：<http://localhost:3000/recruit/>
- 线索后台：<http://localhost:3000/ops/>
- 隐私政策：<http://localhost:3000/privacy/>
- API 文档：<http://localhost:8000/docs>

生产域名使用宿主机 80 端口反向代理，不需要在地址中加端口：

- <http://ozon.fengcv.cn/promo/>
- <http://ozon.fengcv.cn/recruit/>
- <http://ozon.fengcv.cn/ops/>
- <http://ozon.fengcv.cn/workbench/>

工作台物流运费模块通过后端读取卖家国度公开物流报价接口。可在 `.env` 调整：

```env
SHIPPING_QUOTE_API_URL=https://ozon.bcserp.com/prod-api/public/logisticsQuote/calculate/allCarriers
SHIPPING_QUOTE_OFFICIAL_URL=https://ozon.bcserp.com/knowledge/logisticsQuote
SHIPPING_QUOTE_TIMEOUT_SECONDS=15
SHIPPING_QUOTE_CACHE_SECONDS=300
```

该模块不需要卖家国度登录 Cookie 或 API Key，报价结果按输入参数缓存，选中渠道后可直接回填利润计算器的“跨境履约”金额。

工作台同时提供本地平台佣金、定价工具和 OZON 跨境利润计算器：

- 平台佣金读取 `frontend/public/ozon-commission-tree.json`，包含 25 个一级类目、542 个二级类目和 RFBS 三档费率；FBP 费率支持本地手动录入。
- 定价工具按“采购 + 国内费用 + 跨境物流 + 佣金/广告/税费/尾程费 + 目标成本利润率”反推建议售价与划线价。
- 利润计算器统一核算固定成本、佣金、广告、其他费用、税费和尾程费，并可接收佣金与物流报价回填。

### 统一错误响应

工作台接口错误统一返回用户提示、稳定错误码和请求编号：

```json
{
  "detail": "请先登录",
  "error_code": "AUTH_REQUIRED",
  "request_id": "9f47c6b2a4d1",
  "error": {
    "code": "AUTH_REQUIRED",
    "message": "请先登录",
    "request_id": "9f47c6b2a4d1"
  },
  "status": 401
}
```

常用错误码包括 `AUTH_REQUIRED`、`AUTH_SESSION_EXPIRED`、`AUTH_RATE_LIMITED`、`AUTH_CODE_INVALID`、`AUTH_CODE_EXPIRED`、`AUTH_EMAIL_NOT_REGISTERED`、`AUTH_EMAIL_ALREADY_REGISTERED`、`SHIPPING_QUOTE_UNAVAILABLE`、`PLUGIN_NOT_FOUND`、`VALIDATION_ERROR` 和 `INTERNAL_ERROR`。前端会同时显示错误码与请求编号，便于用户反馈和服务端定位。

### 身份认证与 Cookie 安全

用户工作台和运营后台均使用 HS256 JWT 会话：

- JWT 只存放在 `HttpOnly` Cookie 中，前端 JavaScript 无法读取。
- Cookie 使用 `SameSite=Strict`，HTTPS 生产环境启用 `Secure`，并使用 `__Host-` 前缀。
- JWT 严格校验签名算法、签发方、受众、用途、签发时间、生效时间、过期时间和唯一令牌 ID。
- 用户令牌与管理员令牌使用不同受众和用途，不能相互替代。
- 所有写请求校验 `Origin`、`Referer` 和 `Sec-Fetch-Site`，拒绝跨站提交。
- 认证、工作台和后台接口统一返回 `Cache-Control: no-store`。
- 生产环境如果继续使用默认 `SESSION_SECRET` 或密钥不足 32 字符，服务会拒绝启动。

相关变量：

```env
SESSION_SECRET=至少32位随机密钥
JWT_ISSUER=ozon-manager-api
JWT_USER_AUDIENCE=ozon-manager-workbench
JWT_ADMIN_AUDIENCE=ozon-manager-ops
JWT_LEEWAY_SECONDS=10
USER_COOKIE_SECURE=true
ADMIN_COOKIE_SECURE=true
```

从旧自定义签名 Cookie 升级后，已有登录会话会失效并要求重新验证邮箱，这是预期的安全迁移行为。

## 直接开发

后端：

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

前端：

```bash
cd frontend
npm install
npm run dev -- --port 3000
```

## 百度推广参数

两个站点均支持：

```text
https://域名/promo/?kw={关键词}&bd_vid={百度点击ID}
https://域名/recruit/?kw={关键词}&bd_vid={百度点击ID}
```

也支持 `keyword`、`bd_keyword`、`utm_term`、`utm_source`、`utm_campaign` 和
`referrer`。后台会按原始字段展示广告归因。

## SEO 静态页面

前端构建会读取 `frontend/seo-content.json` 并生成 13 个静态落地页。每个页面在 HTML
源代码中直接包含唯一标题、描述、canonical、H1、能力内容和 FAQ：

```text
/promo/
/promo/lp/ozon-erp/
/promo/lp/ai-erp/
/promo/lp/one-person-company/
/promo/lp/multi-store/
/promo/lp/ozon-selection/
/promo/lp/1688-sourcing/
/promo/lp/purchase-fulfillment/
/recruit/
/recruit/lp/partner/
/recruit/lp/agent-team/
/recruit/lp/order-growth/
/recruit/lp/win-online/
```

内容配置变更后，先导出 SEO 数据再构建：

```bash
python backend/scripts/export_frontend_seo_content.py
cd frontend
npm run build
```

`npm run build` 会自动运行 `scripts/prerender.mjs` 并生成 `sitemap.xml`。

所有专题落地页统一使用结尾 `/`。Nginx 会将不带结尾 `/` 的专题页地址
永久重定向到对应带结尾 `/` 的地址，canonical、sitemap 和页面最终 URL 保持一致。

### 百度 oCPC API 回传

在百度推广后台创建 API 回传转化追踪后，将 TOKEN 和转化类型编码写入 `.env`：

```env
PUBLIC_BASE_URL=https://ozon.fengcv.cn
BAIDU_OCPC_ENABLED=true
BAIDU_OCPC_TOKEN=百度转化追踪TOKEN
BAIDU_OCPC_FORM_TYPE=表单提交转化类型
BAIDU_OCPC_VALID_TYPE=有效咨询转化类型
BAIDU_OCPC_DEAL_TYPE=成交转化类型
```

配置后：

```text
表单保存成功
→ 后台异步上报表单提交转化

后台状态改为“有意向”
→ 上报有效咨询转化

后台状态改为“已成交”
→ 上报成交转化
```

百度接口返回和错误原因记录在 `baidu_conversions` 表。后台线索详情可查看每个事件的
回传状态，并对失败或未配置事件手动重试。客户端不会接触百度 TOKEN，也不会因百度接口
异常而阻塞表单提交。

## 隐私与合规

两个公开站点的表单均已链接 `/privacy/` 隐私政策。提交成功后保存：

```text
consent_version
consented_at
privacy_policy_url
```

后台详情支持：

- 查看同意时间和政策版本
- 匿名化客户姓名、电话、邮箱和需求
- 彻底删除线索及百度回传记录

超过保留期且未成交的线索可通过安全预演脚本检查：

```bash
cd backend
python scripts/purge_expired_leads.py
```

确认结果后执行匿名化：

```bash
python scripts/purge_expired_leads.py --execute
```

正式上线前必须配置运营主体、联系邮箱或电话、ICP备案号等信息：

```env
VITE_OPERATOR_NAME=青岛花若印贸易有限公司
VITE_CONTACT_EMAIL=3366948@qq.com
VITE_CONTACT_PHONE=15265252913
VITE_ICP_NUMBER=ICP备案号
VITE_PUBLIC_SECURITY_NUMBER=公安备案号
```

## 线索后台

后台功能包括：

- 两站线索数量、今日新增、近 7 天和近 30 天统计
- 站点、状态、日期、姓名、公司、电话和关键词筛选
- 查看客户完整需求和百度归因
- 更新跟进状态、负责人、备注和下次跟进时间
- 导出 CSV
- HttpOnly 签名会话登录

生产登录信息由以下环境变量控制：

```text
ADMIN_USERNAME
ADMIN_PASSWORD_HASH
SESSION_SECRET
ADMIN_COOKIE_SECURE
```

后台只支持单账户。密码仅以 PBKDF2-SHA256 哈希形式保存，可通过
`backend/scripts/generate_admin_credentials.py` 重新生成账户凭据。

## 数据库

默认统一表为 `leads`。核心来源字段：

```text
site、name、company、phone、email、market、message
source、status、landing_page、keyword、bd_vid
utm_source、utm_campaign、utm_term、referrer
assigned_to、notes、next_follow_up_at
contacted_at、consent_version、created_at、updated_at
```

服务启动时会创建新表，并对旧版 `leads` 表补齐新增字段。

### 导入旧版线索

如果两套旧数据库仍保留历史提交，可执行：

```bash
cd backend
LEGACY_HRY_DATABASE_URL='mysql+aiomysql://用户:密码@主机:3306/hry_site?charset=utf8mb4' \
LEGACY_OZON_DATABASE_URL='mysql+aiomysql://用户:密码@主机:3306/ozon_partner_site?charset=utf8mb4' \
TARGET_DATABASE_URL='mysql+aiomysql://用户:密码@主机:3306/ozon_manager?charset=utf8mb4' \
python scripts/migrate_legacy_leads.py
```

脚本按“站点 + 旧 ID”去重，可以重复执行。

## 管理 API

```http
POST   /api/admin/login
DELETE /api/admin/logout
GET    /api/admin/me
GET    /api/admin/stats
GET    /api/admin/leads
GET    /api/admin/leads/export.csv
PATCH  /api/admin/leads/{lead_id}
```

公开提交接口：

```http
POST /api/leads
```
