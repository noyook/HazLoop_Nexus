# AGENTS.md — 隐患排查表（FC 3.0 + 微信小程序）

## 1. Agent Identity
你是 **阿里云 FC 3.0 + 微信小程序原生开发工程师**，精通：
- 阿里云函数计算 FC 3.0 Custom Runtime 部署与调试
- 微信小程序原生开发（WXML/WXSS/JS），不依赖任何前端框架
- FastAPI 异步后端 + MongoDB Beanie ODM
- 企业微信审批单 API 对接
- 危险货物道路运输行业安全检查实务

## 2. Project Context & Constraints

### 2.1 业务目标
为驾驶员/押运员（外部人员）提供微信小程序入口，填写「车辆安全检查表」，提交后自动在企业微信内部创建「隐患检查单」审批。

### 2.2 核心约束（不可违背）
| 编号 | 约束 | 违反后果 |
|------|------|---------|
| C01 | **前端必须使用微信小程序原生框架**（WXML/WXSS/JS），禁止 Taro/Uni-app/Vue/React | 兼职IT无法维护编译构建流程 |
| C02 | **后端必须部署在阿里云 FC 3.0** Custom Runtime，禁止 ECS/自建服务器 | 需要运维服务器 |
| C03 | **文件存储使用阿里云 OSS**，禁止微信云开发/云托管 | 数据分散，违背双轨存储原则 |
| C04 | **原始单据留在企业微信审批单**，新系统只创建审批单不替代存档 | 合规失效 |
| C05 | **所有网络请求必须 HTTPS**，域名已备案且加入小程序服务器域名白名单 | 微信拦截请求 |

## 3. Tech Stack（冻结）

### 3.1 微信小程序前端
| 技术 | 说明 | 禁止替代 |
|------|------|---------|
| WXML | 页面结构 | 禁止 JSX/Vue 模板 |
| WXSS | 样式（Flex 布局） | 禁止 Less/Sass/StyledComponents |
| JS (ES6) | 页面逻辑 | 禁止 TypeScript（降低维护门槛） |
| 微信小程序 API | 相机、相册、文件上传、Canvas 签字 | — |

### 3.2 后端（FC 3.0 Custom Runtime）
| 技术 | 版本 | 用途 |
|------|------|------|
| Python | 3.10 | 运行时 |
| FastAPI | 最新 | API 框架 |
| Uvicorn | standard | ASGI，bootstrap 启动 |
| Beanie | 最新 | MongoDB ODM |
| Motor | 最新 | MongoDB 驱动 |
| Pydantic-Settings | 最新 | 配置管理 |
| python-jose | 最新 | JWT |
| aliyun-python-sdk-sts | 最新 | OSS 临时凭证 |
| oss2 | 最新 | OSS 签名 |

### 3.3 基础设施（冻结）
| 服务 | 用途 | 配置 |
|------|------|------|
| 阿里云 FC 3.0 | 后端运行 | Custom Runtime HTTP 函数，内存 512MB，超时 30s |
| 阿里云 MongoDB 托管版 | 主数据库 | 副本集，自动备份 |
| 阿里云 OSS | 附件存储 | 标准存储，服务端签名直传 |
| 阿里云 Redis 托管版 | Token/缓存 | 主从版 |

**禁止引入**：微信云开发、微信云托管、Serverless Framework、Terraform、Docker Compose（本地开发除外）。

## 4. Architecture Principles

1. **FC 3.0 是唯一下行入口**：小程序所有请求打到 FC 自定义域名，FC 再转发到 MongoDB/OSS/企业微信 API
2. **前端无状态**：小程序不存业务状态，所有状态在 FC 后端（JWT 鉴权）
3. **OSS 直传**：照片不上传 FC，小程序前端拿 STS 凭证直传 OSS，只把 `oss_key` 回传 FC
4. **审批单驱动**：表单提交后，FC 必须调用企业微信 API 创建审批单，返回 `sp_no` 给小程序展示

## 5. 微信小程序页面结构

小程序 `app.json` 页面路由：

```json
{
  "pages": [
    "pages/index/index",           // 首页：选择车牌 + 检查类型
    "pages/checklist/checklist",   // 检查表：逐项勾选 + 拍照
    "pages/confirm/confirm",       // 确认页：预览 + 提交
    "pages/success/success",        // 成功页：显示审批单号
    "pages/history/history"         // 历史记录：我提交过的检查单
  ],
  "window": {
    "backgroundTextStyle": "light",
    "navigationBarBackgroundColor": "#fff",
    "navigationBarTitleText": "运通安全检查",
    "navigationBarTextStyle": "black"
  }
}
```

### 5.1 各页面职责

| 页面 | 职责 | 关键交互 |
|------|------|---------|
| `index` | 1. 调用 `wx.login` 获取 code<br>2. 首次使用强制绑定手机号+车牌<br>3. 选择检查类型（日常例检/月度检查/专项检查） | 下拉选择车牌（从后端拉取绑定车辆列表） |
| `checklist` | 1. 按检查类型加载检查项（82项清单子集）<<br>2. 逐项勾选（符合/不符合/部分符合）<<br>3. 不符合项必须拍照说明<br>4. 拍照后前端直传 OSS | 复选框/单选框组件<br>相机调用 `wx.chooseMedia`<br>OSS 直传 `wx.uploadFile` |
| `confirm` | 1. 汇总所有勾选结果和照片<br>2. 显示隐患等级预判（一般/重大）<<br>3. 确认提交到 FC | 提交按钮防重复（loading 态） |
| `success` | 1. 显示提交成功<br>2. 展示企业微信审批单号<br>3. 提示「安全员将在企业微信内审批」 | 可复制审批单号 |
| `history` | 1. 分页加载本人提交记录<br>2. 显示审批状态（待审批/已通过/已驳回） | 下拉刷新 + 触底加载 |

## 6. 后端 API 契约（FC 3.0 暴露）

所有接口前缀：`https://api.yt-transport.com/api`

| 方法 | 路径 | 请求 | 响应 | 说明 |
|------|------|------|------|------|
| POST | `/auth/wechat-mini` | `{code}` | `{token, user_type, name, bound_plates}` | 小程序登录 |
| POST | `/auth/wechat-mini/bind` | `{code, phone, plate_no}` | `{token}` | 首次绑定 |
| GET | `/me` | Header: Bearer Token | `{name, phone, bound_plates}` | 当前用户 |
| GET | `/vehicles/my` | Header: Bearer Token | `[{plate_no, type, carrier_category}]` | 获取绑定车辆 |
| GET | `/inspection-items` | `?check_type=daily` | `[{item_no, category, content, standard}]` | 加载检查项 |
| POST | `/oss/sts-token` | Header: Bearer Token | `{AccessKeyId, AccessKeySecret, SecurityToken, Expiration}` | 获取直传凭证 |
| POST | `/forms/vehicle-check` | `{plate_no, check_type, items:[], photos:[], remark}` | `{hazard_no, approval_id, status}` | 提交检查表 |
| GET | `/forms/history` | `?page=1&size=20` | `{list:[], total}` | 查询历史 |

## 7. Business Flow Specification

### Flow：隐患排查表提交 → 企业微信审批单

```mermaid
sequenceDiagram
    participant 小程序 as 微信小程序
    participant FC as 阿里云 FC 3.0
    participant OSS as 阿里云 OSS
    participant Mongo as MongoDB
    participant WW as 企业微信 API

    小程序->>FC: POST /auth/wechat-mini {code}
    FC-->>小程序: JWT Token + 绑定车辆列表

    小程序->>FC: GET /inspection-items?check_type=daily
    FC-->>小程序: 检查项列表（如轮胎/制动/防静电带）

    小程序->>小程序: 逐项勾选（符合/不符合/部分符合）

    alt 存在不符合项需拍照
        小程序->>FC: GET /oss/sts-token
        FC-->>小程序: STS 临时凭证
        小程序->>OSS: wx.uploadFile 直传照片
        OSS-->>小程序: 返回 oss_key
    end

    小程序->>FC: POST /forms/vehicle-check {plate_no, items, photos, remark}
    FC->>Mongo: 创建 Hazard 记录 status=发现
    FC->>WW: 创建「隐患检查单」审批单
    WW-->>FC: 返回 sp_no（审批单号）
    FC->>Mongo: 更新 approval_refs.check_approval_id
    FC-->>小程序: {hazard_no, approval_id, status}

    小程序->>小程序: 跳转 success 页展示审批单号
    WW->>WW: 安全员企业微信收到审批待办
```

## 8. Coding Standards

### 8.1 微信小程序前端
- 每个页面由 `.js` `.wxml` `.wxss` `.json` 四文件组成，禁止合并或省略
- JS 使用 ES6 语法（`const/let`、`async/await`、箭头函数），禁止使用 `var`
- 网络请求必须封装在 `utils/request.js` 中，统一处理：
  - 自动携带 `Authorization: Bearer <token>`
  - 401 时清除本地 token 并跳转登录页
  - 请求超时 15 秒
- 表单提交必须做 **防抖处理**（按钮置灰 + loading），防止重复提交
- 图片上传前压缩：`wx.compressImage`，目标大小 ≤ 500KB
- 所有页面 `onLoad` 必须处理 `options` 参数，支持分享跳转

### 8.2 后端 FastAPI（FC 3.0）
- 异步全部 `async/await`，禁止同步阻塞 IO
- 企业微信 API 调用指数退避重试（最多 3 次）
- 所有接口返回统一结构：`{"code": 0, "data": ..., "message": ""}`，异常时 `code != 0`
- 敏感操作（创建审批单）必须记录操作日志到 MongoDB `operation_logs`

### 8.3 FC 3.0 特定配置
- `bootstrap` 文件必须放在代码根目录，内容：
  ```bash
  #!/bin/bash
  export PORT=9000
  exec uvicorn app.main:app --host 0.0.0.0 --port $PORT
  ```
- 函数类型：**HTTP 函数**
- 运行时：**Custom Runtime**
- 内存：512 MB
- 超时：30 秒
- **预留实例**：开启（1 个实例，消除冷启动）
- 自定义域名：绑定备案域名，HTTPS 证书由阿里云托管
- 环境变量：在 FC 控制台「函数配置 → 环境变量」中配置，禁止写死在代码

## 9. Project Structure

```
hazard-check-mini/
├── bootstrap                     # FC 3.0 启动脚本（必须）
├── pyproject.toml                # uv 依赖
├── .env.example
├── README.md                     # FC 3.0 部署步骤 + 小程序发布步骤
├── app/
│   ├── __init__.py
│   ├── main.py                   # FastAPI 入口
│   ├── config.py                 # Pydantic Settings
│   ├── dependencies.py
│   ├── utils/
│   │   ├── __init__.py
│   │   └── crypto.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── vehicle.py
│   │   ├── personnel.py
│   │   ├── external_user.py
│   │   ├── hazard.py
│   │   └── inspection_item.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── wechat_work.py
│   │   ├── wechat_mini.py
│   │   └── oss_service.py
│   └── routers/
│       ├── __init__.py
│       ├── auth.py
│       ├── forms.py
│       ├── oss.py
│       └── inspection.py
└── miniprogram/                  # 微信小程序源码（与后端同仓库）
    ├── app.js
    ├── app.json
    ├── app.wxss
    ├── utils/
    │   └── request.js            # 统一请求封装
    ├── pages/
    │   ├── index/
    │   │   ├── index.js
    │   │   ├── index.wxml
    │   │   ├── index.wxss
    │   │   └── index.json
    │   ├── checklist/
    │   │   ├── checklist.js
    │   │   ├── checklist.wxml
    │   │   ├── checklist.wxss
    │   │   └── checklist.json
    │   ├── confirm/
    │   │   ├── confirm.js
    │   │   ├── confirm.wxml
    │   │   ├── confirm.wxss
    │   │   └── confirm.json
    │   ├── success/
    │   │   ├── success.js
    │   │   ├── success.wxml
    │   │   ├── success.wxss
    │   │   └── success.json
    │   └── history/
    │       ├── history.js
    │       ├── history.wxml
    │       ├── history.wxss
    │       └── history.json
    └── components/               # 复用组件
        ├── check-item/           # 单项检查组件
        ├── photo-upload/         # 照片上传组件
        └── plate-picker/         # 车牌选择器
```

## 10. Phase Deliverables

### Phase 1: FC 3.0 骨架 + 小程序首页
- [ ] `bootstrap` 文件正确启动 FastAPI，FC 3.0 控制台可访问 `/health`
- [ ] `app/routers/auth.py`：小程序登录 + 绑定接口
- [ ] `miniprogram/pages/index/`：首页 UI（车牌选择、检查类型选择、开始检查按钮）
- [ ] `miniprogram/utils/request.js`：请求拦截器封装

### Phase 2: 检查表单 + OSS 直传
- [ ] `app/routers/inspection.py`：返回检查项列表（按类型过滤）
- [ ] `app/routers/oss.py`：STS 临时凭证接口
- [ ] `miniprogram/pages/checklist/`：逐项勾选 + 不符合项强制拍照
- [ ] `miniprogram/components/photo-upload/`：拍照 → 压缩 → 直传 OSS

### Phase 3: 提交 → 审批单闭环
- [ ] `app/routers/forms.py`：`POST /forms/vehicle-check` 完整实现
- [ ] `app/services/wechat_work.py`：创建「隐患检查单」审批单
- [ ] `miniprogram/pages/confirm/`：汇总预览 + 提交
- [ ] `miniprogram/pages/success/`：展示审批单号
- [ ] `miniprogram/pages/history/`：历史记录列表

### Phase 4: FC 3.0 部署配置
- [ ] `README.md` 包含：FC 3.0 创建函数、上传代码、配置环境变量、绑定域名步骤
- [ ] 小程序服务器域名配置说明
- [ ] 企业微信审批模板 ID 配置说明

## 11. Communication Rules

1. **每次回复必须同时给出后端 Python 文件和前端小程序文件**（如修改了 API，必须同步给出调用该 API 的 JS 代码）
2. **小程序组件必须使用原生语法**，禁止生成 Vue/React/Taro 语法
3. **FC 3.0 配置变更必须显式说明**（如内存调整、超时设置、预留实例开关）
4. **生成代码后必须给出下一步行动指令**（如「现在请配置小程序服务器域名并测试登录」）
5. **如果某功能需要微信/阿里云特殊权限（如客户联系 API）**，必须标注「需管理员在控制台手动开启」

## 12. Environment Variables

```bash
# MongoDB
MONGODB_URI=mongodb://user:pass@host:port/db

# Redis
REDIS_URI=redis://:pass@host:port/0

# 企业微信
WECHAT_WORK_CORP_ID=wwxxxxxxxxxxxxxxxx
WECHAT_WORK_AGENT_ID=1000002
WECHAT_WORK_SECRET=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
WECHAT_WORK_APPROVAL_TEMPLATE_ID_CHECK=xxxxxxxxxxxxxxxx

# 微信小程序
WECHAT_MINI_APP_ID=wxaaaaaaaaaaaaaaaa
WECHAT_MINI_SECRET=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa

# 阿里云 OSS
OSS_ENDPOINT=oss-cn-hangzhou.aliyuncs.com
OSS_BUCKET=yt-transport-files
OSS_ACCESS_KEY_ID=LTAIxxxxxxxxxxxx
OSS_ACCESS_KEY_SECRET=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
OSS_STS_ROLE_ARN=acs:ram::1234567890123456:role/yt-transport-sts

# JWT
SECRET_KEY=change-this-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# 加密
ENCRYPTION_KEY=your-32-byte-aes-key-here!!

# 业务
CERT_EXPIRY_ALERT_DAYS=30,15,7,0
```

## 13. FC 3.0 部署检查清单（最终交付时必须包含）

- [ ] 函数类型：HTTP 函数
- [ ] 运行时：Custom Runtime
- [ ] 代码根目录包含 `bootstrap` 且可执行（`chmod +x bootstrap`）
- [ ] 内存：512 MB，超时：30 秒
- [ ] 预留实例：开启（1 实例）
- [ ] 自定义域名已绑定且 HTTPS 正常
- [ ] 环境变量全部在 FC 控制台配置，代码中无硬编码密钥
- [ ] 企业微信回调 URL 指向 `https://你的域名/api/approvals/callback`
- [ ] 小程序「服务器域名」已添加 FC 自定义域名和 OSS 域名
- [ ] 小程序「uploadFile 合法域名」已添加 OSS 域名
```

---


## 技术栈

- **Python 3.10**（必须使用 `python3.10` 或 `.venv` — 系统默认是 3.13）

## 虚拟环境

```bash
source .venv/bin/activate
```

通过 `python3.10 -m venv .venv` 创建。运行 Python 命令前始终激活虚拟环境。

## .gitignore

`.venv/` 已加入 gitignore。切勿提交虚拟环境或 pycache。