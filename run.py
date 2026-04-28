#!/usr/bin/env python3
import os
from app import create_app

app = create_app()

if __name__ == '__main__':
    # debug 由 FLASK_DEBUG 环境变量驱动 (dev compose 设 1, prod 默认 0)
    debug = os.getenv('FLASK_DEBUG', '0') == '1'
    app.run(host='0.0.0.0', port=5001, debug=debug, use_reloader=debug)
