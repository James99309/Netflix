"""北向接口占位 (阶段 8).

本地单项目部署的云端平台, 预留给未来"上级云端平台"接入的两个端点方向:
  - 本地 → 上级: 定期上报本项目综合状态 (设备/人员/告警 等汇总)
  - 上级 → 本地: 下发命令 / 拉取运行时快照

实现策略:
  - 本次只做 **占位** (stub): 接口存在、签名确定、返回空结构;
  - 具体业务逻辑留给接入上级云端时再填。
  - 占位路径统一前缀 /api/northbound/, 不承担任何真实业务。

占位设计原则:
  1. 保持响应结构稳定 (前端/上级云端可以先基于占位签合约)
  2. 所有端点要求 @role_required('admin') 或同等授权, 避免误触发
  3. 响应里带 "stub": true 明确提示未实现

后续 (未来云端接入时) 需要补的事:
  - 上报端点: 把各模块聚合查询拆出来放 app/services/northbound.py
  - 下发端点: 实现本地命令队列 / 配置同步 / 驱动下发等
  - 认证: 约定上级云端的签名方案 (HMAC / mTLS / JWT exchange)
  - 幂等/重试: 命令指令要有 idempotency-key
"""
from flask import Blueprint, jsonify

from app.utils.auth import role_required

bp = Blueprint('northbound', __name__)


@bp.route('/api/northbound/status', methods=['GET'])
@role_required('admin')
def get_status():
    """占位: 本地项目综合状态快照 (供上级云端拉取或本地 push)."""
    return jsonify({
        'stub': True,
        'implemented': False,
        'note': '北向接口占位; 待对接上级云端平台时实现 (app/services/northbound.py)',
        'data': {
            'project': None,
            'systems': [],
            'gateways': [],
            'devices_count': 0,
            'personnel_count': 0,
            'alarms_pending': 0,
        },
    })


@bp.route('/api/northbound/report-status', methods=['POST'])
@role_required('admin')
def post_report_status():
    """占位: 本地 → 上级云端上报综合状态."""
    return jsonify({
        'stub': True,
        'implemented': False,
        'note': '占位端点, 待实现时 POST 聚合数据到上级云端',
    }), 202


@bp.route('/api/northbound/pull-commands', methods=['POST'])
@role_required('admin')
def post_pull_commands():
    """占位: 本地拉取上级云端的命令/配置。"""
    return jsonify({
        'stub': True,
        'implemented': False,
        'note': '占位端点, 待实现时返回上级云端 issue 的命令列表',
        'commands': [],
    })


@bp.route('/api/northbound/ack-command', methods=['POST'])
@role_required('admin')
def post_ack_command():
    """占位: 本地回执"命令已执行完毕" 给上级云端。"""
    return jsonify({
        'stub': True,
        'implemented': False,
        'note': '占位端点, 待实现 idempotency-key + 状态回传',
    }), 202
