# 运通安全检查 — 车辆隐患排查表

## 项目说明
驾驶员/押运员通过微信小程序填写「车辆安全检查表」，提交后自动在企业微信创建「隐患检查单」审批。

## 技术架构
- **前端**: 微信小程序原生（WXML/WXSS/JS）
- **后端**: 阿里云 FC 3.0 Custom Runtime + FastAPI
- **数据库**: 阿里云 MongoDB 托管版
- **文件存储**: 阿里云 OSS（STS 直传）
- **审批**: 企业微信审批 API

## 项目结构
```
├── bootstrap                     # FC 3.0 启动脚本
├── pyproject.toml                # Python 依赖
├── app/
│   ├── main.py                   # FastAPI 入口
│   ├── config.py                 # Pydantic Settings
│   ├── database.py               # MongoDB 连接（Beanie ODM）
│   ├── dependencies.py           # JWT 鉴权依赖
│   ├── models/                   # MongoDB 数据模型
│   ├── routers/                  # API 路由
│   └── services/                 # 业务服务
└── miniprogram/                  # 微信小程序源码
    ├── utils/request.js          # 统一请求封装
    ├── components/               # 复用组件
    └── pages/                    # 页面
```

## FC 3.0 部署步骤

### 1. 创建函数
1. 登录阿里云 FC 3.0 控制台
2. 创建函数 → HTTP 函数 → Custom Runtime（custom.debian10）
3. 内存：512 MB，超时：30 秒
4. 开启预留实例（1 个实例，消除冷启动）

### 2. 上传代码
```bash
# 安装依赖
source .venv/bin/activate
pip install -e .

# 打包部署（排除虚拟环境和缓存）
zip -r deploy.zip . -x ".venv/*" ".git/*" "tests/*" ".env" "__pycache__/*"
```

### 3. 配置环境变量
在 FC 控制台 → 函数配置 → 环境变量中配置（参考 `.env.example`）：
- MongoDB 连接、JWT 密钥、企业微信凭证、OSS 凭证

### 4. 绑定域名
1. 域名 CNAME 到 FC 3.0 默认域名（`${uid}.${regionId}.fc.aliyuncs.com`）
2. 在 FC 控制台 → 域名管理 → 绑定自定义域名
3. HTTPS 证书由阿里云托管

### 5. 配置小程序
1. 小程序后台 → 开发 → 开发设置 → 服务器域名
   - request 合法域名：添加 FC 自定义域名
   - uploadFile 合法域名：添加 OSS 域名（`*.oss-cn-hangzhou.aliyuncs.com`）
2. 提交代码审核并发布

## 环境变量
所有环境变量在 FC 控制台配置，详见 `.env.example`。

## 本地开发
```bash
# 激活虚拟环境
source .venv/bin/activate

# 安装依赖
pip install -e ".[dev]"

# 启动服务
uvicorn app.main:app --reload --port 8000

# 运行测试
pytest tests/ -v
```

## API 接口
所有接口前缀：`/api`

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /auth/wechat-mini | 小程序登录 |
| POST | /auth/wechat-mini/bind | 首次绑定手机号+车牌 |
| GET | /me | 当前用户信息 |
| GET | /vehicles/my | 绑定车辆列表 |
| GET | /inspection-items | 检查项列表 |
| POST | /oss/sts-token | OSS 直传凭证 |
| POST | /forms/vehicle-check | 提交检查表 |
| GET | /forms/history | 历史记录 |
| GET | /health | 健康检查 |
