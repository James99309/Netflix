import click
from datetime import date as date_type
from app.extensions import db
from app.models import (
    Area, Floor, Personnel, ProductType, Device, DeviceBinding,
    PatrolCheckpoint, PatrolRoute, PatrolRoutePoint, PatrolPlan,
)


def register_cli(app):

    @app.cli.command('init-db')
    @click.option('--seed', is_flag=True, default=True, help='Seed demo data')
    def init_db(seed):
        """Create tables and optionally seed demo data."""
        db.create_all()
        click.echo('Tables created.')

        if seed and Area.query.count() == 0:
            _seed_demo_data()
            click.echo('Demo data seeded.')
        elif not seed:
            click.echo('Skipped seeding.')
        else:
            click.echo('Data already exists, skipped seeding.')

    @app.cli.command('drop-db')
    def drop_db():
        """Drop all tables (destructive!)."""
        if click.confirm('Drop ALL tables?'):
            db.drop_all()
            click.echo('All tables dropped.')

    @app.cli.command('cleanup-orphan-targets')
    @click.option('--dry-run', is_flag=True, default=False,
                  help='只打印不删除,用于先确认影响面')
    def cleanup_orphan_targets(dry_run):
        """清理 driver_targets 表中指向已删除/不存在 SA 的孤立行。

        历史上 disable_service_account 不级联清理,导致这种残留。新 SA 删除
        已自带级联,此命令用于处理老数据 / 偶发漂移。
        """
        from app.models.service_account import ServiceAccount
        from app.models.driver import DriverTarget

        active_sa_ids = {
            sa.id for sa in ServiceAccount.query.filter(
                ServiceAccount.deleted_at.is_(None)
            ).all()
        }
        orphans = DriverTarget.query.filter(
            ~DriverTarget.edge_sa_id.in_(active_sa_ids) if active_sa_ids
            else DriverTarget.edge_sa_id.isnot(None)
        ).all()

        if not orphans:
            click.echo('No orphan driver_targets found.')
            return

        click.echo(f'Found {len(orphans)} orphan target(s):')
        for t in orphans:
            click.echo(
                f'  id={t.id} edge_sa_id={t.edge_sa_id} '
                f'type_id={t.type_id} version_id={t.version_id} status={t.status}'
            )

        if dry_run:
            click.echo('(dry-run: no changes made)')
            return

        if not click.confirm(f'Delete these {len(orphans)} orphan target(s)?'):
            click.echo('Aborted.')
            return

        for t in orphans:
            db.session.delete(t)
        db.session.commit()
        click.echo(f'Deleted {len(orphans)} orphan target(s).')


def _seed_demo_data():
    """Insert demo areas, floors, personnel, and devices."""
    # ── Areas ──
    a1 = Area(name='公司大楼',
              center_lng=121.3775, center_lat=31.2785,
              bounds_sw_lng=121.3770, bounds_sw_lat=31.2780,
              bounds_ne_lng=121.3780, bounds_ne_lat=31.2790,
              sort_order=0)
    a2 = Area(name='厂房',
              center_lng=121.3795, center_lat=31.2765,
              bounds_sw_lng=121.3790, bounds_sw_lat=31.2760,
              bounds_ne_lng=121.3800, bounds_ne_lat=31.2770,
              sort_order=1)
    a3 = Area(name='施总小窝',
              center_lng=121.3795, center_lat=31.2785,
              bounds_sw_lng=121.3792, bounds_sw_lat=31.2782,
              bounds_ne_lng=121.3798, bounds_ne_lat=31.2788,
              sort_order=2)
    db.session.add_all([a1, a2, a3])
    db.session.flush()

    # ── Floors ──
    # scale=100 px/m placeholder (用户可在 Wizard 里重新标定. 契约 v1: 写 indoor_pos 要求 scale 非空)
    f1 = Floor(area_id=a1.id, name='2层', sort_order=0, scale=100)
    f2 = Floor(area_id=a1.id, name='1层', sort_order=1, scale=100)
    f3 = Floor(area_id=a1.id, name='3层', sort_order=2, scale=100)
    f4 = Floor(area_id=a2.id, name='1层', sort_order=0, scale=100)
    f5 = Floor(area_id=a3.id, name='1层', sort_order=0, scale=100)
    db.session.add_all([f1, f2, f3, f4, f5])
    db.session.flush()

    # ── Personnel ──
    center = [121.3775, 31.2785]
    db.session.add_all([
        Personnel(name='李健', phone='15873777810', gender='男', age=61,
                  employee_id='EMP001', department='测试部',
                  location_desc='公司大楼 · 2层',
                  position_lng=center[0], position_lat=center[1],
                  area_id=a1.id, floor_id=f1.id,
                  indoor_pos_x=5.5, indoor_pos_y=3.5, is_online=True),  # 米 (契约 v1)
        Personnel(name='施颖皓', phone='13020270461', gender='男', age=58,
                  employee_id='EMP002', department='李健保安部',
                  location_desc='公司大楼 · 1层',
                  position_lng=center[0], position_lat=center[1],
                  area_id=a1.id, floor_id=f2.id,
                  indoor_pos_x=6.5, indoor_pos_y=4.5, is_online=True),  # 米 (契约 v1)
        Personnel(name='王磊', phone='13800138003', gender='男', age=35,
                  employee_id='EMP003', department='保洁部',
                  location_desc='厂房附近',
                  position_lng=center[0] + 0.0020, position_lat=center[1] - 0.0020,
                  is_online=True),
        Personnel(name='赵敏', phone='13800138004', gender='女', age=28,
                  employee_id='EMP004', department='客房服务部',
                  location_desc='离线 · 物业中心',
                  position_lng=center[0] - 0.0015, position_lat=center[1] + 0.0012,
                  is_online=False),
    ])

    # ── Product Types ──
    pt1 = ProductType(product_type='信道机', name='Mark1000 MAX', model='SLR5300', brand='和源通信', mn='HYPSM400')
    pt2 = ProductType(product_type='近端机', name='IntelliRepeater 200', model='RFS-400 LT', brand='和源通信', mn='HYR2SI400')
    pt3 = ProductType(product_type='远端机', name='IntelliRepeater 300R', model='RFT-BD4410 LT', brand='和源通信', mn='HYR3SI400')
    pt4 = ProductType(product_type='对讲机', name='PNR2000', model='PNR2000', brand='和源通信', mn='HYTD4MA')
    pt5 = ProductType(product_type='智能座充', name='SmartCharger S6', model='SC-S6', brand='和源通信', mn='HYSC600')
    pt6 = ProductType(product_type='信道机', name='Mark2000', model='SLR8000', brand='和源通信', mn='HYPSM800')
    db.session.add_all([pt1, pt2, pt3, pt4, pt5, pt6])
    db.session.flush()

    # ── Devices ──
    db.session.add_all([
        Device(name='XDJ01', device_type='信道机',
               location_desc=f'公司大楼 · 2层',
               position_lng=center[0], position_lat=center[1],
               area_id=a1.id, floor_id=f1.id,
               indoor_pos_x=7.5, indoor_pos_y=6.5,  # 米 (契约 v1)
               status='online', icon='radio'),
        Device(name='XDJ02', device_type='信道机',
               location_desc=f'公司大楼 · 1层',
               position_lng=center[0], position_lat=center[1],
               area_id=a1.id, floor_id=f2.id,
               indoor_pos_x=5.5, indoor_pos_y=5.5,  # 米 (契约 v1)
               status='online', icon='radio'),
        Device(name='JDJ03', device_type='近端机',
               location_desc='厂房',
               position_lng=center[0] + 0.0025, position_lat=center[1] - 0.0022,
               status='online', icon='router'),
        Device(name='YDJ05', device_type='远端机',
               location_desc='施总小窝',
               position_lng=center[0] + 0.0020, position_lat=center[1],
               status='offline', icon='wifi-off'),
        Device(name='DJJ12', device_type='对讲机',
               location_desc='园区西门 · 告警',
               position_lng=center[0] - 0.0020, position_lat=center[1] - 0.0005,
               status='alert', icon='radio'),
        Device(name='ZC02', device_type='智能座充',
               location_desc='充电站',
               position_lng=center[0] + 0.0012, position_lat=center[1] + 0.0015,
               status='online', icon='battery-charging'),
    ])

    # ── Patrol Demo Data ──
    cp1 = PatrolCheckpoint(name='东门岗', type='outdoor',
                           position_lng=121.3780, position_lat=31.2790)
    cp2 = PatrolCheckpoint(name='北侧通道', type='outdoor',
                           position_lng=121.3775, position_lat=31.2795)
    cp3 = PatrolCheckpoint(name='西门岗', type='outdoor',
                           position_lng=121.3770, position_lat=31.2785)
    cp4 = PatrolCheckpoint(name='南侧停车场', type='outdoor',
                           position_lng=121.3775, position_lat=31.2778)
    cp5 = PatrolCheckpoint(name='2层机房', type='indoor',
                           area_id=a1.id, floor_id=f1.id,
                           indoor_pos_x=6.0, indoor_pos_y=4.0)  # 米 (契约 v1)
    db.session.add_all([cp1, cp2, cp3, cp4, cp5])
    db.session.flush()

    r1 = PatrolRoute(name='园区外围巡更', mode='seq')
    db.session.add(r1)
    db.session.flush()
    for i, cp in enumerate([cp1, cp2, cp3, cp4]):
        db.session.add(PatrolRoutePoint(route_id=r1.id, checkpoint_id=cp.id, seq_order=i))

    r2 = PatrolRoute(name='楼内自由巡更', mode='random')
    db.session.add(r2)
    db.session.flush()
    for i, cp in enumerate([cp5, cp1]):
        db.session.add(PatrolRoutePoint(route_id=r2.id, checkpoint_id=cp.id, seq_order=i))
    db.session.flush()

    # Device binding (bind walkie-talkie DJJ12 to 李健)
    djj12 = Device.query.filter_by(name='DJJ12').first()
    lj = Personnel.query.filter_by(name='李健').first()
    if djj12 and lj:
        db.session.add(DeviceBinding(personnel_id=lj.id, device_id=djj12.id))

    # Patrol plan
    plan1 = PatrolPlan(
        name='日常外围巡更',
        route_id=r1.id,
        personnel_id=lj.id if lj else 1,
        start_date=date_type(2026, 3, 1),
        end_date=date_type(2026, 12, 31),
        time_start='08:00',
        time_end='17:00',
        schedule='daily',
    )
    db.session.add(plan1)

    # ── Users ──
    from app.models.user import User
    if User.query.count() == 0:
        admin_user = User(account='admin', realname='系统管理员', role='admin')
        admin_user.set_password('admin123')
        op_user = User(account='operator1', realname='张运营', phone='13800000001', role='operator')
        op_user.set_password('123456')
        svc_user = User(account='service1', realname='李服务', phone='13800000002', role='service')
        svc_user.set_password('123456')
        db.session.add_all([admin_user, op_user, svc_user])

    db.session.commit()
