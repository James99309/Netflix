"""device-xml.xml 解析 — 上传驱动时调一次,提取告警码和参数定义。

老系统 XML 结构(参考 udp_channel_machine-1.0.0):
    <drive>
        <name>...</name> <code>...</code> <uniqueKey>...</uniqueKey>
        <driVersion>V1.0.0</driVersion> <port>8091</port>
        <driveType>DEV_ZNZC</driveType> <description>...</description>
        <deviceModel><model>HYGCT6P</model></deviceModel>
        <deviceParam>
            <param>
                <paramName>...</paramName> <paramCode>...</paramCode>
                <type>1</type> <valType>4</valType>
                <valScope/> <defValue/> <devType>DEV_ZNZC</devType>
                <paramNuit/> <sortNum>1</sortNum> <powerRW>R</powerRW>
            </param>
        </deviceParam>
        <deviceAlarm>
            <alarm><alarmName>温度告警</alarmName><alarmCode>V_GJZT_WDGJ</alarmCode></alarm>
        </deviceAlarm>
    </drive>
"""
import logging
from pathlib import Path
from xml.etree import ElementTree as ET

logger = logging.getLogger(__name__)


_DRIVE_FIELDS = ('name', 'code', 'uniqueKey', 'driVersion', 'port', 'driveType', 'description')
_PARAM_FIELDS = ('paramName', 'paramCode', 'type', 'valType', 'valScope',
                 'defValue', 'devType', 'paramNuit', 'sortNum', 'powerRW',
                 'dataClass')   # G-019.5: 数据形态分类 config/telemetry/status, 未填视为 None
_ALARM_FIELDS = ('alarmName', 'alarmCode')

_VALID_DATA_CLASSES = ('config', 'telemetry', 'status')


def _text(el, tag):
    child = el.find(tag)
    if child is None or child.text is None:
        return ''
    return child.text.strip()


def _bool_text(el, tag):
    """Sprint 1: 读 bool 标签 (true/1/yes -> True, 其余 False, 缺失 False)."""
    v = _text(el, tag).lower()
    return v in ('true', '1', 'yes', 'y')


def _param_health_thresholds(p):
    """Sprint 1: 读 <healthDefaultThresholds> 子节点 (greenMin/Max + yellowMin/Max).

    返回 dict (仅含真实出现的子键, float) 或 None (无此节点 / 无有效数字).
    """
    holder = p.find('healthDefaultThresholds')
    if holder is None:
        return None
    out = {}
    for key in ('greenMin', 'greenMax', 'yellowMin', 'yellowMax'):
        child = holder.find(key)
        if child is not None and child.text:
            try:
                out[key] = float(child.text.strip())
            except (ValueError, TypeError):
                pass
    return out or None


def parse_device_xml(xml_path: str) -> dict:
    """解析驱动 XML 清单。文件不存在/非法 XML → ValueError。"""
    path = Path(xml_path)
    if not path.is_file():
        raise ValueError(f'device-xml.xml not found: {xml_path}')
    try:
        tree = ET.parse(str(path))
    except ET.ParseError as e:
        raise ValueError(f'invalid XML: {e}') from e

    root = tree.getroot()
    if root.tag != 'drive':
        raise ValueError(f'root tag must be <drive>, got <{root.tag}>')

    drive = {f: _text(root, f) for f in _DRIVE_FIELDS}
    if not drive['code']:
        raise ValueError('<code> missing or empty')

    models = []
    dm = root.find('deviceModel')
    if dm is not None:
        for m in dm.findall('model'):
            if m.text and m.text.strip():
                # G-024 S2.2: 部分驱动 device-xml.xml 把 model 写成 "RFS-400 LT/M,DEV_JDJ"
                # 形式 (逗号后是 driveType 后缀)。G-017 边缘过滤是把这字段跟 ProductType.model
                # 做精确字面 in_(...) 比对, 后缀会让所有匹配失败 → 设备永不被边缘拉到。
                # 这里入库前剥掉 ",DEV_*" 后缀, 保持跟 ProductType.model 一致。
                models.append(m.text.strip().split(',')[0].strip())

    params = []
    dp = root.find('deviceParam')
    if dp is not None:
        for p in dp.findall('param'):
            entry = {f: _text(p, f) for f in _PARAM_FIELDS}
            if not entry['paramCode']:
                logger.warning('xml_parser: skip <param> with empty paramCode')
                continue
            # Sprint 1: 健康度三标签 (不存在则 False/None, 向后兼容老驱动)
            entry['is_health_metric'] = _bool_text(p, 'healthMetric')
            entry['is_common_metric'] = _bool_text(p, 'isCommonMetric')
            entry['health_default_thresholds'] = _param_health_thresholds(p)
            # G-019.5: dataClass 校验, 非法值视为缺失 (老驱动 XML 没这字段 → None)
            dc = entry.get('dataClass') or ''
            entry['dataClass'] = dc if dc in _VALID_DATA_CLASSES else None
            params.append(entry)

    alarms = []
    da = root.find('deviceAlarm')
    if da is not None:
        for a in da.findall('alarm'):
            entry = {f: _text(a, f) for f in _ALARM_FIELDS}
            if not entry['alarmCode']:
                logger.warning('xml_parser: skip <alarm> with empty alarmCode')
                continue
            alarms.append(entry)

    return {'drive': drive, 'models': models, 'params': params, 'alarms': alarms}


def extract_meta_from_zip(zip_path: str, scratch_dir: str) -> dict:
    """从 .driver ZIP 抽取关键文件,返回 {device_xml, application_properties, spring_port}。

    解压到 scratch_dir 下,调用方负责清理。device_xml/application_properties 为 None 表示缺。
    """
    import os
    import zipfile

    os.makedirs(scratch_dir, exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(scratch_dir)

    device_xml = None
    app_props = None
    for root, _, files in os.walk(scratch_dir):
        for fn in files:
            full = os.path.join(root, fn)
            if fn == 'device-xml.xml':
                device_xml = full
            elif fn == 'application.properties':
                app_props = full

    spring_port = None
    application_name = None
    if app_props:
        with open(app_props, encoding='utf-8', errors='ignore') as f:
            for line in f:
                line = line.strip()
                if line.startswith('server.port'):
                    try:
                        spring_port = int(line.split('=', 1)[1].strip())
                    except (ValueError, IndexError):
                        pass
                elif line.startswith('spring.application.name'):
                    application_name = line.split('=', 1)[1].strip() or None

    return {
        'device_xml': device_xml,
        'application_properties': app_props,
        'spring_port': spring_port,
        'application_name': application_name,
    }
