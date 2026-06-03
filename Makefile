# Netflex 部署运维 Makefile
# 使用: 在 /root/Netflex_claude/Netflex 目录下执行 make <target>
#
# 设计原则:
#   - dev/prod 用 docker-compose override 区分
#   - 关键操作走 Makefile, 不让人记 docker-compose 长命令
#   - smoke 强制跑, 避免"deploy 完不验证"

.PHONY: help dev prod build build-fe deploy redeploy logs status restart smoke ssh down version mock-up mock-down mock-logs terminal-north-build terminal-north-up terminal-north-logs

.DEFAULT_GOAL := help

COMPOSE := docker compose -f docker-compose.bundle.yml
COMPOSE_DEV := $(COMPOSE) -f docker-compose.dev.yml

help:
	@echo "Netflex 部署运维 — 在 Netflex/ 目录下用 make <target>"
	@echo ""
	@echo "  开发流程 (源码热挂, Flask 自动 reload):"
	@echo "    make dev          启动开发模式容器"
	@echo "    make build-fe     vite build 前端 (host npm build, dist 自动反映)"
	@echo ""
	@echo "  生产部署:"
	@echo "    make build        rebuild image (前端+后端整体打包进 image)"
	@echo "    make deploy       build + 重启容器 + smoke (推荐用这个)"
	@echo "    make redeploy     deploy 别名"
	@echo "    make prod         切回生产模式 (不挂源码)"
	@echo ""
	@echo "  运维:"
	@echo "    make logs         跟随 app 日志"
	@echo "    make status       容器状态"
	@echo "    make restart      仅重启容器 (不重新 build)"
	@echo "    make ssh          进 app 容器 shell"
	@echo "    make smoke        端到端 smoke 测试"
	@echo "    make version      容器代码 vs HEAD 版本对比"
	@echo "    make down         停 stack"

# ========== 开发流程 ==========
dev:
	@echo "==> 启动 dev 模式 (源码热挂 + Flask debug)"
	$(COMPOSE_DEV) up -d app
	@echo "[OK] dev 容器运行中. 改 *.py 自动 reload, 改前端跑 'make build-fe' 即可"
	@$(MAKE) -s status

build-fe:
	@echo "==> vite build 前端"
	docker run --rm -v $(PWD)/frontend:/app -w /app node:20-slim npm run build
	@echo "[OK] frontend/dist 已更新 (dev 模式下容器内自动反映)"

# ========== 生产部署 ==========
build:
	@echo "==> rebuild image (master/branch 当前代码 → image)"
	$(COMPOSE) build app
	@echo "[OK] image 已重建"

deploy: build
	@echo "==> 启动新 image (替换运行中容器)"
	$(COMPOSE) up -d app
	@echo "[OK] 容器已切到新 image. 等待 5s 启动..."
	@sleep 5
	@$(MAKE) -s smoke

redeploy: deploy

prod:
	@echo "==> 切回 prod 模式 (不挂源码, 用 image 内代码)"
	$(COMPOSE) up -d app
	@$(MAKE) -s status

# ========== 运维 ==========
logs:
	$(COMPOSE) logs -f app --tail=100

status:
	@docker ps --filter name=netflex- --format 'table {{.Names}}\t{{.Status}}\t{{.Image}}'

restart:
	$(COMPOSE) restart app

ssh:
	docker exec -it netflex-app sh

smoke:
	@echo "==> Smoke test"
	@printf "  容器 area.py SHA1:  "; docker exec netflex-app sha1sum app/models/area.py | awk '{print $$1}'
	@printf "  Host  area.py SHA1: "; sha1sum app/models/area.py | awk '{print $$1}'
	@printf "  beacons API:       "; curl -fsS -o /dev/null -w 'HTTP %{http_code}\n' http://localhost:5003/api/beacons?floor_id=18 || echo 'FAIL'
	@printf "  app create:        "; docker exec netflex-app python -c 'from app import create_app; create_app(); print("OK")' 2>&1 | tail -1
	@printf "  terminal-north:    "; curl -fsS -o /dev/null -w 'HTTP %{http_code}\n' http://localhost:18080/v1/health || echo 'FAIL'

version:
	@echo "==> 容器代码 vs git HEAD 对比"
	@CONTAINER_SHA=$$(docker exec netflex-app sha1sum app/models/area.py | awk '{print $$1}'); \
	HEAD_SHA=$$(sha1sum app/models/area.py | awk '{print $$1}'); \
	echo "  Container area.py SHA1: $$CONTAINER_SHA"; \
	echo "  Host (HEAD) area.py SHA1: $$HEAD_SHA"; \
	if [ "$$CONTAINER_SHA" = "$$HEAD_SHA" ]; then \
		echo "  [OK] 容器代码 = HEAD"; \
	else \
		echo "  [DRIFT] 容器代码 ≠ HEAD, 跑 'make deploy' 同步"; \
	fi

down:
	$(COMPOSE) down

# ========== Mock 定位 publisher (位置中台 Spec A, profile=mock) ==========
# 只起 mock-position-publisher 这一个服务, 不碰运行中的 app (保持 dev 模式).
# 需要 MOCK_INGEST_TOKEN env (长效 JWT, identity=管理员用户 id).
mock-up:
	@if [ -z "$$MOCK_INGEST_TOKEN" ]; then echo "ERROR: MOCK_INGEST_TOKEN env required (export MOCK_INGEST_TOKEN=<jwt>)"; exit 1; fi
	$(COMPOSE) --profile mock up -d --build mock-position-publisher
	@echo "[OK] mock-position-publisher 启动. 看日志: make mock-logs"

mock-down:
	$(COMPOSE) --profile mock rm -sf mock-position-publisher

mock-logs:
	docker logs -f mock-position-publisher

# ========== terminal-north (位置服务北向 API) ==========
terminal-north-build:
	$(COMPOSE) build terminal-north

terminal-north-up:
	$(COMPOSE_DEV) up -d terminal-north

terminal-north-logs:
	docker logs -f netflex-terminal-north
