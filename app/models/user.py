from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    account = db.Column(db.String(100), nullable=False)  # unique enforced via partial index
    password_hash = db.Column(db.String(256), nullable=False)
    realname = db.Column(db.String(100), default='')
    nickname = db.Column(db.String(100), default='')          # 昵称
    phone = db.Column(db.String(20), default='')
    email = db.Column(db.String(100))                         # 邮箱（软删软唯一）
    avatar = db.Column(db.String(255), default='')            # 头像
    gender = db.Column(db.String(10), default='')             # 性别
    summary = db.Column(db.String(255), default='')           # 个人简介
    province = db.Column(db.String(20), default='')           # 省
    city = db.Column(db.String(20), default='')               # 市
    county = db.Column(db.String(20), default='')             # 区
    push_enabled = db.Column(db.Boolean, default=False)       # 是否接收推送

    # 权限/租户
    role = db.Column(db.String(20), nullable=False, default='operator')  # admin/service/fire/operator（合并字段）
    type = db.Column(db.String(20), default='user')                      # 老字段：user/admin
    work_unit_type = db.Column(db.Integer, default=0)                    # 老字段：0管理员 1服务 2消防 3运营
    work_unit_id = db.Column(db.Integer)                                 # 所属单位 FK（work_units 表后续模块建）

    status = db.Column(db.Integer, default=1)  # 1=active, 0=frozen

    # 阶段 5: 首次登录强改密码 + 记最近改密时间
    must_change_password = db.Column(db.Boolean, default=False, nullable=False)
    password_changed_at = db.Column(db.DateTime, nullable=True)

    # VIP（老系统 App 端保留）
    is_vip = db.Column(db.Boolean, default=False)
    vip_mode = db.Column(db.String(50), default='')
    is_vip_auto_renew = db.Column(db.Boolean, default=False)
    vip_auto_renew_mode = db.Column(db.Integer, default=0)
    vip_overtime = db.Column(db.DateTime, nullable=True)

    last_login_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))
    deleted_at = db.Column(db.DateTime, nullable=True)  # 软删除

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            'id': self.id,
            'account': self.account,
            'realname': self.realname,
            'nickname': self.nickname,
            'phone': self.phone,
            'email': self.email,
            'avatar': self.avatar,
            'gender': self.gender,
            'summary': self.summary,
            'province': self.province,
            'city': self.city,
            'county': self.county,
            'push_enabled': self.push_enabled,
            'role': self.role,
            'type': self.type,
            'work_unit_type': self.work_unit_type,
            'work_unit_id': self.work_unit_id,
            'status': self.status,
            'must_change_password': bool(self.must_change_password),
            'password_changed_at': self.password_changed_at.isoformat() if self.password_changed_at else None,
            'is_vip': self.is_vip,
            'vip_mode': self.vip_mode,
            'is_vip_auto_renew': self.is_vip_auto_renew,
            'vip_auto_renew_mode': self.vip_auto_renew_mode,
            'vip_overtime': self.vip_overtime.isoformat() if self.vip_overtime else None,
            'last_login_at': self.last_login_at.isoformat() if self.last_login_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
