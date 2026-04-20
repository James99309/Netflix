# NetFlex 一键部署

## 前置要求
- Docker 20+、Docker Compose v2（`docker compose` 命令可用）
- 5003 端口空闲
- **国内部署建议配 Docker 镜像加速器**（见文末附录 A）

## 部署步骤

```bash
# 1. 解压
tar xzf netflex-bundle.tar.gz
cd Netflex

# 2. 启动（首次会自动构建镜像 + 初始化数据库，约 2 分钟）
docker compose -f docker-compose.bundle.yml up -d

# 3. 等 10 秒，访问
open http://localhost:5003
```

## 默认账户
| 角色 | 账号 | 密码 |
|---|---|---|
| 管理员 | admin | admin |
| 服务单位 | svc_test1 | test123 |
| 运营单位 | op_test1 | test123 |
| 消防监督 | fire_test1 | test123 |
| 工程（虹桥） | eng_test1 | test123 |

> ⚠️ 测试版默认口令 `admin`，上线前务必通过「用户管理」改成强口令。

## 常用命令
```bash
# 查看日志
docker compose -f docker-compose.bundle.yml logs -f app

# 停止
docker compose -f docker-compose.bundle.yml down

# 完全重置（含数据）
docker compose -f docker-compose.bundle.yml down -v
docker compose -f docker-compose.bundle.yml up -d
```

## 首次启动失败的恢复（重要）

如果 `docker compose up -d` 首次启动后 `netflex-db` 日志出现任何 **ERROR**
（外键冲突、重复键、schema mismatch、端口占用等），PG 卷会留下
**"半初始化"** 状态——表建了一半，但下次再启动会看到 "Skipping
initialization"，于是永远处于残缺状态。

**修复方法必须带 `-v` 彻底清卷重来**：

```bash
docker compose -f docker-compose.bundle.yml logs netflex-db   # 先看错在哪
docker compose -f docker-compose.bundle.yml down -v           # 删 volume
docker compose -f docker-compose.bundle.yml up -d             # 重新初始化
```

不带 `-v` 的 `down` + `up` 是 **不够的**。

## 目录说明
```
Netflex/
├── DEPLOY.md                    本文件
├── docker-compose.bundle.yml    部署入口
├── Dockerfile                   后端镜像
├── requirements.txt             Python 依赖
├── app/                         后端代码（Flask）
├── frontend/                    前端代码（Vue 3）
├── db/
│   ├── netflex-init.sql         初始数据（首次启动自动加载）
│   └── README.md
└── uploads/                     图片上传目录（挂载到容器）
```

## 端口/密码修改
编辑 `docker-compose.bundle.yml`：
- `ports: "5003:5001"` 改左侧宿主端口
- `POSTGRES_PASSWORD` 和 `DATABASE_URL` 里的密码要同步改
- `JWT_SECRET_KEY` 生产环境务必改成随机字符串

---

## 附录 A：国内网络环境优化

### A.1 Docker 镜像加速器

部署机如果拉 `postgres:15-alpine` / `python:3.11-slim-bookworm` 长时间卡
或超时，给 Docker daemon 加镜像源。

`/etc/docker/daemon.json`（没有就新建）：

```json
{
  "registry-mirrors": [
    "https://docker.mirrors.ustc.edu.cn",
    "https://hub-mirror.c.163.com",
    "https://mirror.baidubce.com"
  ]
}
```

改完重启 docker：
```bash
sudo systemctl daemon-reload
sudo systemctl restart docker
```

### A.2 Debian/Python apt 与 pip 源

边缘网关镜像（`netflex-edge-gateway/Dockerfile`）默认已切清华源（apt +
pip），出海部署时 `docker build --build-arg USE_CN_MIRROR=0` 关掉。

本 Netflex 平台镜像通常只拉 `postgres` 和 Python 依赖，拉慢时优先配 A.1
的 Docker 镜像加速器即可；如仍不够可在 `Dockerfile` 的 `pip install`
前加 `-i https://pypi.tuna.tsinghua.edu.cn/simple` 手动切。
