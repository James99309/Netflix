#!/usr/bin/env python3
"""DDP-S1 M2 (Plan C): backfill alarms.severity_at_create for NULL rows.

Note: does NOT touch rows that already have a value. Does NOT modify Alarm.level
(that field does not exist; severity_at_create is the canonical level source per Plan C).

Usage:
    docker exec netflex-app python scripts/ddp_s1_severity_backfill.py --dry-run
    docker exec netflex-app python scripts/ddp_s1_severity_backfill.py --commit
"""
import sys
import os
import argparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, db
from app.models.alarm import Alarm, AlarmCode
from app.routes.alarms import _resolve_alarm_metadata


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--commit", action="store_true")
    parser.add_argument("--batch-size", type=int, default=500)
    args = parser.parse_args()

    if not args.dry_run and not args.commit:
        print("error: must specify --dry-run or --commit")
        return 2

    app = create_app()
    with app.app_context():
        ac_map = {ac.code: ac for ac in AlarmCode.query.all()}
        print("load alarm_codes: {} rows".format(len(ac_map)))

        q = Alarm.query.filter(Alarm.severity_at_create.is_(None))
        total = q.count()
        print("candidate alarms (severity_at_create NULL): {} rows".format(total))

        if total == 0:
            print("nothing to backfill")
            return 0

        changed = 0
        processed = 0
        for a in q.yield_per(args.batch_size):
            processed += 1
            ac = ac_map.get(a.alarm_type)
            new_level, _, _, _ = _resolve_alarm_metadata(
                a.device_id, a.alarm_type, ac, driver_version_id=a.driver_version_id,
            )
            if args.commit:
                a.severity_at_create = new_level
            changed += 1
            if changed <= 20:
                print("  alarm id={} type={}: severity_at_create -> {!r}".format(a.id, a.alarm_type, new_level))
            if args.commit and processed % args.batch_size == 0:
                db.session.commit()
                print("  ... committed batch {}".format(processed))

        print("processed {} rows, changed {} rows".format(processed, changed))

        if args.commit:
            db.session.commit()
            print("COMMITTED")
        else:
            print("DRY RUN")

    return 0


if __name__ == "__main__":
    sys.exit(main())
