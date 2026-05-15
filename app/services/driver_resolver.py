"""Driver dictionary resolver — 按"设备所属网关的 active 版本"选字典。

历史问题: 抽屉/遥测字典默认按 DriverVersion.uploaded_at desc 取最新匹配 device_models 的版本
(devices.py:1252-1257 旧逻辑), 跟边缘 JVM 实际跑哪版 (DriverTarget.is_active) 完全解耦。
后果: 上传新版本立即影响所有展示, 多网关并存时全平台展示一套字典, 改 paramCode/unit 会导致
显示与实际错位 (字典与运行时不一致)。

本模块改读取层: 按 device.gateway_id 路由到 DriverTarget(is_active=True), 然后在该网关
当前激活的若干 DriverVersion 里按 device_models 匹配出对应版本。fallback 路径退回到
product_type.driver_version_id, 保持向后兼容。

详细背景见 plan: ~/.claude/plans/zany-bouncing-widget.md
"""
import os
from typing import Optional, Tuple

from app.models import Device, ProductType, DriverTarget, DriverVersion


# Feature flag — 出问题时切回 0 即恢复旧行为 (devices.py:1252-1257 的 uploaded_at desc 逻辑)
DICT_BY_ACTIVE = os.getenv('DRIVER_DICT_BY_ACTIVE', '1') == '1'

# capabilities 里这俩任一存在即视为"驱动管理"类设备, 需要 resolve 字典。
# 其余 (manual_managed / fixed_position / ble_beacon 等) 不查驱动字典, 直接短路。
_DRIVER_MANAGED_CAPS = ('driver_managed', 'remote_control')


# (DriverVersion | None, dict_source 字符串, DriverTarget | None)
# dict_source 取值:
#   'active_target'         正常路径
#   'fallback_product_type' 退回 product_type.driver_version_id
#   'legacy_uploaded_at'    Feature flag off, 走旧"最新上传"逻辑
#   'none:<reason>'         全部 resolve 失败, reason 取值见 plan 3.2 节
ResolveResult = Tuple[Optional[DriverVersion], str, Optional[DriverTarget]]


def resolve_active_driver_version(device: Device) -> ResolveResult:
    """主入口 — 按 plan 设计逐步 resolve。

    优先级:
      1. capabilities 短路 (manual_managed 类设备直接 not_driver_managed)
      2. Feature flag off → 走旧 legacy 逻辑
      3. gateway_id + device_models 匹配 active DriverTarget
      4. fallback 到 product_type.driver_version_id
      5. none + reason
    """
    pt = ProductType.query.get(device.device_type_id) if device.device_type_id else None

    # 0. 短路: 非驱动管理类设备 (天线/信标/合路器/双工器/电池等 manual_managed)
    if pt is not None:
        caps = pt.capabilities or []
        if isinstance(caps, list) and not any(c in caps for c in _DRIVER_MANAGED_CAPS):
            return None, 'none:not_driver_managed', None

    # 1. Feature flag — 出事一键回退
    if not DICT_BY_ACTIVE:
        return _legacy_resolve_by_uploaded_at(device, pt)

    # 2. 网关
    if not device.gateway_id:
        return _try_fallback(device, pt, 'device_no_gateway')

    # 3. 产品类型 (capabilities 短路已查过 pt, 这里 pt None 才走 fallback)
    if pt is None:
        return _try_fallback(device, None, 'no_product_type')

    device_model = pt.model or pt.name
    if not device_model:
        return _try_fallback(device, pt, 'no_product_type')

    # 4. 遍历该网关 active 指派, 按 device_models 匹配
    active_targets = DriverTarget.query.filter_by(
        edge_sa_id=device.gateway_id,
        is_active=True,
        deleted_at=None,
    ).all()

    for target in active_targets:
        v = DriverVersion.query.filter_by(
            id=target.version_id, deleted_at=None,
        ).first()
        if v and device_model in (v.device_models or []):
            return v, 'active_target', target

    # 5. 该网关无匹配 → 区分"没指派"还是"指派的版本被软删"
    if not active_targets:
        return _try_fallback(device, pt, 'no_active_target')

    # 指派了但都没匹配本型号 (常见: 网关装了别的驱动类型) → 仍按 no_active_target
    return _try_fallback(device, pt, 'no_active_target')


def _try_fallback(device: Device, pt: Optional[ProductType],
                  reason: str) -> ResolveResult:
    """正常路径失败时退回 product_type.driver_version_id (管理员手动绑定的字典)。

    退回成功返回 (v, 'fallback_product_type', None)。
    退回也失败返回 (None, f'none:{reason}', None), reason 是触发 fallback 的原因。
    """
    if pt is None and device.device_type_id:
        pt = ProductType.query.get(device.device_type_id)

    if pt and pt.driver_version_id:
        v = DriverVersion.query.filter_by(
            id=pt.driver_version_id, deleted_at=None,
        ).first()
        if v:
            return v, 'fallback_product_type', None

    return None, f'none:{reason}', None


def _legacy_resolve_by_uploaded_at(device: Device,
                                    pt: Optional[ProductType]) -> ResolveResult:
    """Feature flag off 时的旧逻辑 — 跟 devices.py:1252-1257 改造前一致。

    按 uploaded_at desc 遍历所有版本, 第一个 device_models 包含本设备型号的即为命中。
    用于灰度阶段出问题时的快速回退。
    """
    model = None
    if pt is not None:
        model = pt.model or pt.name
    if not model:
        return None, 'none:no_product_type', None

    versions = (DriverVersion.query
                .filter(DriverVersion.deleted_at.is_(None))
                .order_by(DriverVersion.uploaded_at.desc())
                .all())
    matched = next(
        (v for v in versions if v.device_models and model in v.device_models),
        None,
    )
    if matched:
        return matched, 'legacy_uploaded_at', None
    return None, 'none:no_active_target', None


def summarize_active_target(target: Optional[DriverTarget]) -> Optional[dict]:
    """构造 active_target 摘要字典 — 给前端展示用 (gateway 名 / 版本 / 状态)。

    target=None 时返回 None。Avoid eager-loading ServiceAccount 在调用方做。
    """
    if target is None:
        return None

    # Lazy imports — 避免 driver_resolver 跟更多 model 耦合
    from app.models import ServiceAccount
    sa = ServiceAccount.query.get(target.edge_sa_id)
    v = DriverVersion.query.get(target.version_id)
    return {
        'gateway_id': target.edge_sa_id,
        'gateway_name': sa.name if sa else None,
        'version_id': target.version_id,
        'version': v.version if v else None,
        'status': target.status,
        'last_error': target.last_error,
    }
