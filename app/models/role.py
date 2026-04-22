"""角色 / 权限 / 分配关系 - 操作级 RBAC。

模型说明:
  - Role: 角色, is_system 内置不可删不可改 slug
  - Permission: 操作级权限, code 唯一 (module:action 格式, 如 'user:create')
  - RolePermission: 角色 × 权限 M:N
  - UserRole: 用户 × 角色 M:N (本地单项目不需 project_id)

设计原则:
  - admin 用户不走 role_permissions, 直接硬编码 is_system=true + slug='admin' → 全权
  - 其他角色的权限来自 role_permissions 绑定
  - 过渡期 users.role 字段并存, 以兼容旧 @role_required 装饰器
"""

from datetime import datetime, timezone
from app.extensions import db


class Role(db.Model):
    __tablename__ = 'roles'

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(32), nullable=False, unique=True)
    name = db.Column(db.String(64), nullable=False)
    description = db.Column(db.Text, nullable=True)
    is_system = db.Column(db.Boolean, nullable=False, default=False)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime,
                           default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))
    deleted_at = db.Column(db.DateTime, nullable=True)

    def to_dict(self, include_permissions=False):
        d = {
            'id': self.id,
            'slug': self.slug,
            'name': self.name,
            'description': self.description,
            'is_system': self.is_system,
            'sort_order': self.sort_order,
        }
        if include_permissions:
            perms = db.session.query(Permission).join(
                RolePermission, RolePermission.permission_id == Permission.id,
            ).filter(RolePermission.role_id == self.id).all()
            d['permissions'] = [p.code for p in perms]
        return d


class Permission(db.Model):
    __tablename__ = 'permissions'

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(64), nullable=False, unique=True)
    module = db.Column(db.String(32), nullable=False, index=True)
    label = db.Column(db.String(128), nullable=False)
    description = db.Column(db.Text, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'code': self.code,
            'module': self.module,
            'label': self.label,
            'description': self.description,
        }


class RolePermission(db.Model):
    __tablename__ = 'role_permissions'

    role_id = db.Column(db.Integer,
                        db.ForeignKey('roles.id', ondelete='CASCADE'),
                        primary_key=True)
    permission_id = db.Column(db.Integer,
                              db.ForeignKey('permissions.id', ondelete='CASCADE'),
                              primary_key=True)


class UserRole(db.Model):
    __tablename__ = 'user_roles'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer,
                        db.ForeignKey('users.id', ondelete='CASCADE'),
                        nullable=False, index=True)
    role_id = db.Column(db.Integer,
                        db.ForeignKey('roles.id', ondelete='CASCADE'),
                        nullable=False, index=True)
    assigned_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    assigned_by = db.Column(db.Integer,
                            db.ForeignKey('users.id', ondelete='SET NULL'),
                            nullable=True)

    __table_args__ = (
        db.UniqueConstraint('user_id', 'role_id', name='uq_user_role'),
    )