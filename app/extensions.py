from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from apscheduler.schedulers.background import BackgroundScheduler

db = SQLAlchemy()
jwt = JWTManager()

# G-027 (2026-05-19): 健康度调度器 (周期算分 → health_score_history).
# 实例在 extensions 持有, jobs + start 在 create_app 末尾通过文件锁保护启动.
scheduler = BackgroundScheduler(timezone='UTC')
