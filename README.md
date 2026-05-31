# 二手车商城系统

基于 Python Flask 的二手车商城管理系统，包含前台用户浏览和后台管理功能。

## 功能介绍

### 前台（普通用户）
- 浏览二手车列表，查看车辆图片、价格、品牌、车型、年份、里程等信息
- 按关键词搜索、按品牌筛选、按价格区间筛选
- 查看车辆详情页面
- 提交咨询信息（姓名、电话、留言）

### 后台（管理员）
- 管理员登录/退出
- 仪表盘：车辆统计、咨询统计、最新咨询
- 车辆管理：新增、编辑、删除、上架/下架车辆
- 图片上传：支持上传车辆图片（jpg/png/gif/webp）
- 咨询记录：查看用户提交的所有咨询信息

## 技术栈

- **后端**: Python 3 + Flask
- **数据库**: SQLite (SQLAlchemy ORM)
- **前端**: HTML + CSS (纯手写，无框架依赖)
- **认证**: Flask-Login
- **图片处理**: Pillow

## 快速开始

### 1. 创建并激活虚拟环境

**Windows (PowerShell):**
```powershell
cd 二手车商城
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Windows (CMD):**
```cmd
cd 二手车商城
python -m venv venv
venv\Scripts\activate.bat
```

**macOS / Linux:**
```bash
cd 二手车商城
python3 -m venv venv
source venv/bin/activate
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 初始化演示数据

```bash
python -m app.seed
```

此命令会自动创建数据库并插入演示数据：
- 管理员账号：`admin` / `admin123`
- 12 辆演示车辆（含自动生成的占位图片）
- 5 条演示咨询记录

### 4. 启动应用

```bash
python run.py
```

### 5. 访问系统

| 页面 | 地址 |
|------|------|
| 前台首页 | http://127.0.0.1:5000/ |
| 车辆详情 | http://127.0.0.1:5000/car/1 |
| 管理后台登录 | http://127.0.0.1:5000/admin/login |
| 管理后台仪表盘 | http://127.0.0.1:5000/admin/ |

## 项目结构

```
二手车商城/
├── app/
│   ├── __init__.py          # Flask 应用工厂
│   ├── models.py            # 数据模型（Admin, Car, Inquiry）
│   ├── routes.py            # 前台路由
│   ├── admin_routes.py      # 后台管理路由
│   ├── seed.py              # 演示数据初始化脚本
│   ├── static/
│   │   ├── css/style.css    # 全局样式
│   │   └── uploads/         # 车辆图片上传目录
│   └── templates/
│       ├── main_base.html   # 前台基础模板
│       ├── index.html       # 前台首页（车辆列表）
│       ├── car_detail.html  # 车辆详情页
│       ├── inquiry.html     # 咨询表单页
│       └── admin/
│           ├── base.html    # 后台基础模板
│           ├── login.html   # 管理员登录页
│           ├── dashboard.html # 仪表盘
│           ├── cars.html    # 车辆列表管理
│           ├── car_form.html # 车辆新增/编辑表单
│           └── inquiries.html # 咨询记录列表
├── instance/
│   └── cars.db              # SQLite 数据库文件（运行后生成）
├── venv/                    # 虚拟环境目录
├── run.py                   # 启动入口
├── requirements.txt         # Python 依赖
└── README.md                # 本文档
```

## 默认账号

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 管理员 | admin | admin123 |
| 普通用户 | zhangsan | 123456 |
| 普通用户 | lisi | 123456 |
| 普通用户 | wangwu | 123456 |
