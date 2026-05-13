import os
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        'postgresql://nijie@localhost:5432/netflex'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # S8: gunicorn gthread 16 threads 需要更大的连接池, 默认 5+10 (=15) 在 C=16 时会等
    # pool_pre_ping: 长闲置连接被 PG 端 close 时不让请求蹦, 自动重连
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_size': 20,
        'max_overflow': 30,
        'pool_pre_ping': True,
        'pool_recycle': 3600,
    }
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads', 'floor_plans')
    MAX_CONTENT_LENGTH = 200 * 1024 * 1024  # 200MB (real 老驱动 ZIP 30MB+,留余量)

    # JWT
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'dev-secret-change-in-production')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(days=7)

    # Redis
    REDIS_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')
