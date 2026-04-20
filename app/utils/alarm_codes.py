"""Alarm code seed data.

Ported verbatim from NetFlex.old/NetFlex30/xunjian-server/config/alarm_type.php.
Contains 30 codes native to the PDT/DAS radio base station domain
(信道机/近端机/远端机/合路平台). Codes are non-contiguous and two pairs of
duplicate names (12/14 收无光告警, 16/18 发无光告警) are preserved intentionally
to match the legacy dictionary.

The `level` field is a new addition (not present in legacy); defaults here are
editable post-seed via the AlarmRules admin page (writes back to
alarm_codes.level).
"""

ALARM_CODES = [
    {'code': '1',  'name': '风扇告警',           'level': 'medium'},
    {'code': '2',  'name': '掉电告警',           'level': 'critical'},
    {'code': '3',  'name': '功放电压上限告警',    'level': 'high'},
    {'code': '4',  'name': '功放电压下限告警',    'level': 'high'},
    {'code': '5',  'name': '驻波告警',           'level': 'high'},
    {'code': '6',  'name': '过温告警',           'level': 'high'},
    {'code': '7',  'name': '发射功率下线告警',    'level': 'medium'},
    {'code': '8',  'name': '联网告警',           'level': 'critical'},
    {'code': '10', 'name': '下行输入过功率告警',  'level': 'high'},
    {'code': '11', 'name': '上行输出过功率告警',  'level': 'high'},
    {'code': '12', 'name': '收无光告警',         'level': 'high'},
    {'code': '14', 'name': '收无光告警',         'level': 'high'},
    {'code': '16', 'name': '发无光告警',         'level': 'high'},
    {'code': '18', 'name': '发无光告警',         'level': 'high'},
    {'code': '20', 'name': '模组故障',           'level': 'critical'},
    {'code': '21', 'name': '离线告警',           'level': 'critical'},
    {'code': '22', 'name': '光口0断开',          'level': 'high'},
    {'code': '23', 'name': '光口1断开',          'level': 'high'},
    {'code': '24', 'name': '光口2断开',          'level': 'high'},
    {'code': '25', 'name': '光口3断开',          'level': 'high'},
    {'code': '29', 'name': '下行输出过功率告警',  'level': 'high'},
    {'code': '31', 'name': '上行ALC告警',        'level': 'medium'},
    {'code': '32', 'name': '下行ALC告警',        'level': 'medium'},
    {'code': '35', 'name': '欠功率告警',         'level': 'high'},
    {'code': '36', 'name': '欠压告警',           'level': 'high'},
    {'code': '37', 'name': '电压低告警',         'level': 'medium'},
    {'code': '38', 'name': '温度过高告警',       'level': 'high'},
    {'code': '39', 'name': '温度过低告警',       'level': 'medium'},
    {'code': '40', 'name': '电压过高告警',       'level': 'high'},
    {'code': '41', 'name': '电压过低告警',       'level': 'medium'},
]
