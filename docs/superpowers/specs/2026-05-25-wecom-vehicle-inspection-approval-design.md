# 车辆安全检查审批系统 — 设计文档

## 概述

在企业微信自建应用中构建车辆安全检查审批系统。司机通过手机逐项检查并拍照上传，提交后安全管理员抢单审批。

## 技术栈

| 层 | 选型 |
|---|---|
| 后端框架 | FastAPI (Python 3.10) |
| 数据库 | MongoDB (motor 异步驱动) |
| 前端 | 原生 HTML + JS（无框架） |
| 图片存储 | 服务端本地磁盘，MongoDB 记录路径 |
| 通知 | 企业微信应用消息推送 API |
| 认证 | 账号密码 + JWT |

## 数据模型

### User

```
{
  _id: ObjectId,
  username: str,          // 唯一
  password_hash: str,
  role: "driver" | "admin",
  display_name: str,
  created_at: datetime
}
```

### InspectionCategory（预设配置）

```
{
  _id: ObjectId,
  name: str,              // 如"证件类"
  order: int,             // 排序
  items: [
    { check_item: str, order: int }
  ]
}
```

预置 8 大类：

| 序号 | 类别名 | 检查项数量 |
|---|---|---|
| 1 | 证件类 | 行驶证、营运证、保险、驾驶证、从业资格证有效期；年检、交强险、环保标志 |
| 2 | 车辆外观与安全设备 | 车身损坏/变形/锈蚀、安全标识牌、灭火器/灭火毯、静电接地线 |
| 3 | 发动机舱内部 | 蓄电池、冷却液、机油燃油、风扇皮带、转向液、制动液 |
| 4 | 车辆外观检查 | 风窗玻璃、后视镜、轮胎胎压、刮水器、灯光反射器、号牌、危险标识牌、侧后防护、反光标识、导静电拖线、保险杠、火花熄灭器、灭火器、危险警告标志牌 |
| 5 | 发动机启动后 | 运转平稳无异响、仪表报警装置、洗涤器刮水器、气压制动气压 |
| 6 | 驾驶室内部 | 安全带、内后视镜、转向盘自由行程(≤15°)、踏板自由行程、变速器、驻车制动、卫星定位终端、防护用品 |
| 7 | 罐体与厢体检查 | 罐体涂层/标志、紧急切断阀(闭止状态)、安全附件、装卸附件、紧固件、检验证书有效期 |
| 8 | 货物装载与固定 | 货物装载固定情况，防移动/泄漏 |

### InspectionReport

```
{
  _id: ObjectId,
  license_plate: str,
  driver_id: ObjectId,       // ref User
  driver_name: str,
  status: "pending" | "processing" | "approved" | "rejected",
  items: [
    {
      category_name: str,
      check_item: str,
      passed: bool,
      photos: [str],          // 文件路径列表
      remark: str             // 可选备注
    }
  ],
  admin_id: ObjectId | null,
  admin_name: str | null,
  note: str | null,           // 审批意见
  created_at: datetime,
  updated_at: datetime
}
```

索引：`{ status: 1, created_at: -1 }`, `{ driver_id: 1, created_at: -1 }`, `{ admin_id: 1, created_at: -1 }`

### Photo

```
{
  _id: ObjectId,
  filename: str,
  path: str,                  // 磁盘路径
  report_id: ObjectId,
  item_index: int,            // 对应 items 中的索引
  uploaded_at: datetime
}
```

## API 设计

### 认证

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | /api/auth/login | 登录，返回 JWT |
| POST | /api/auth/logout | 登出 |

### 检查类别

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | /api/categories | 获取 8 大类预定义检查项 |

### 检查报告

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | /api/reports | 创建检查报告（司机提交） |
| GET | /api/reports | 报告列表（司机看自己的，管理员看待审批的） |
| GET | /api/reports/:id | 报告详情 |
| PUT | /api/reports/:id/lock | 抢单锁定 |
| PUT | /api/reports/:id/approve | 审批通过 |
| PUT | /api/reports/:id/reject | 驳回（附审批意见） |

### 图片

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | /api/upload | 上传图片，返回路径 |
| GET | /api/uploads/{filename} | 获取图片 |

## 抢单机制

1. 管理员查看 `status=pending` 的报告列表
2. 点击"抢单" → `PUT /api/reports/:id/lock`
3. 服务端使用 MongoDB 原子操作：
   ```
   find_one_and_update(
     { _id: id, status: "pending" },
     { $set: { status: "processing", admin_id: current_user, admin_name: "..." } }
   )
   ```
4. 如果返回 None，说明已被别人锁定，返回冲突错误
5. 成功后其他管理员不能再操作该报告

## 审批流程

```
司机提交 → status: pending
                ↓
管理员抢单 → status: processing
                ↓
       ┌───────┴───────┐
       ↓                ↓
   通过              驳回
status: approved   status: rejected
```

## 企微通知

司机提交报告后，后端调用企微消息推送 API：

- 接口：`POST /cgi-bin/message/send`
- 消息类型：textcard（文本卡片）
- 内容：车牌号、提交时间、检查项异常摘要
- 链接：管理员审批详情页 URL
- 接收人：所有 `role=admin` 的用户（通过 userid 列表）

需要提前准备：

- CorpID、AgentID、AgentSecret
- 获取 access_token
- 自建应用消息模板（需在白名单 IP 内）

## 前端页面

### 司机端

1. **登录页** — 账号密码输入
2. **首页** — 两个入口：发起检查 / 我的历史
3. **检查表单页**
   - 顶部门牌号输入
   - 8 大类别分段展示，每段可折叠展开
   - 每个检查项：名称 + ✅/❌ 按钮 + 拍照上传按钮 + 已拍预览
   - 底部提交按钮
4. **历史列表页** — 卡片列表，显示车牌、时间、状态标签
5. **报告详情页** — 只读查看检查结果和照片

### 管理端

1. **登录页**
2. **待审批列表** — 所有 pending/processing 报告，显示"抢单"按钮或"被 XXX 处理中"
3. **审批详情页** — 逐项查看检查结果和照片，照片可放大
   - 底部：通过 / 驳回（需填写意见）
4. **已处理列表** — 自己审批过的历史

## 项目结构

```
hazloop-approval/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI 入口
│   ├── config.py            # 配置
│   ├── database.py          # MongoDB 连接
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── report.py
│   │   └── category.py
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── reports.py
│   │   ├── categories.py
│   │   └── upload.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── auth_service.py
│   │   ├── report_service.py
│   │   ├── wecom_service.py
│   │   └── upload_service.py
│   └── static/
│       ├── index.html
│       ├── css/style.css
│       ├── driver/
│       │   ├── form.html
│       │   ├── history.html
│       │   └── report-detail.html
│       └── admin/
│           ├── pending.html
│           ├── review.html
│           └── history.html
├── uploads/
├── scripts/
│   └── init_db.py           # 初始化预设数据
├── requirements.txt
└── .env
```

## 部署依赖

- Python 3.10
- MongoDB（本地或远程）
- 企业微信自建应用配置（CorpID, AgentID, Secret）
- 服务器需要能访问外网（调用企微 API）
- 上传目录需配置 Web 服务可写权限

## 环境变量

```
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB=hazloop_approval
JWT_SECRET=your-secret-key
UPLOAD_DIR=./uploads
WECOM_CORP_ID=xxx
WECOM_AGENT_ID=xxx
WECOM_AGENT_SECRET=xxx
BASE_URL=http://your-domain.com
```
