#!/usr/bin/env python3
"""DDP-S1 M1: driver_alarm_codes level/category inherit from alarm_codes.

Logic: for each driver_alarm_codes row where standard_code is not null
and level or category is NULL, inherit from alarm_codes. Do not overwrite existing values.

Usage:
    docker exec netflex-app python scripts/ddp_s1_dac_inherit_from_std.py --dry-run
    docker exec netflex-app python scripts/ddp_s1_dac_inherit_from_std.py --commit
"""
import sys
import os
import argparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, db
from app.models.alarm import AlarmCode
from app.models.driver import DriverAlarmCode


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--commit", action="store_true")
    args = parser.parse_args()

    if not args.dry_run and not args.commit:
        print("error: must specify --dry-run or --commit")
        return 2

    app = create_app()
    with app.app_context():
        ac_map = {ac.code: ac for ac in AlarmCode.query.all()}
        print("load alarm_codes: {} rows".format(len(ac_map)))

        targets = DriverAlarmCode.query.filter(
            DriverAlarmCode.standard_code.isnot(None),
            db.or_(
                DriverAlarmCode.level.is_(None),
                DriverAlarmCode.category.is_(None),
            )
        ).all()
        print("candidate dac (standard_code mapped but level/category missing): {} rows".format(len(targets)))

        changed = 0
        skipped_no_std_match = 0
        for d in targets:
            ac = ac_map.get(d.standard_code)
            if not ac:
                skipped_no_std_match += 1
                continue
            actions = []
            if d.level is None and ac.level:
                actions.append("level NULL -> {}".format(ac.level))
                if args.commit:
                    d.level = ac.level
            if d.category is None and ac.category:
                actions.append("category NULL -> {}".format(ac.category))
                if args.commit:
                    d.category = ac.category
            if actions:
                changed += 1
                print("  dac id={} code={} std={}: {}".format(d.id, d.code, d.standard_code, ", ".join(actions)))

        print("changed {} rows, skipped (standard_code not found in alarm_codes) {} rows".format(changed, skipped_no_std_match))

        if args.commit:
            db.session.commit()
            print("COMMITTED")
        else:
            print("DRY RUN done")

    return 0


if __name__ == "__main__":
    sys.exit(main())
