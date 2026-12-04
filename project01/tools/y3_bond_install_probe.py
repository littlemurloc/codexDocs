"""Historical pilot installer; its write entry point is retired."""

import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

import y3_bond_combined_stage as stage


def row_ids(path):
    return {int(row[0]) for row in stage.market.read(path)['table_data']['data'][2:]}


def expected_changes(formal_map, probe, payload, previous=None):
    market, eca = stage.market, stage.eca
    formal = formal_map.resolve().parents[1]
    old = market.build_payload(formal_map)
    baseline = {f'maps/map3/{rel}': doc for rel, doc in old.items()}
    baseline.update(market.build_table_resources(formal_map, old[eca.UNIVERSE]))
    changes = {}
    for rel, doc in payload.items():
        target = probe / rel
        if not target.resolve().is_relative_to(probe):
            raise ValueError(f'Path escapes test project: {rel}')
        if target.exists():
            current = market.read(target)
            if current == doc:
                continue
            reference = formal / rel
            last = previous / rel if previous is not None else None
            if (current != baseline.get(rel)
                    and (not reference.is_file() or current != market.read(reference))
                    and (last is None or not last.is_file() or current != market.read(last))):
                raise ValueError(f'Unrecognized test project changes: {rel}')
        changes[rel] = target
    return changes


def install(formal_map, *, update=False):
    raise SystemExit('The bond pilot was retired after formal acceptance. Do not recreate or reinstall it.')


def _historical_install(formal_map, *, update=False):
    stage.require_complete()
    market, eca = stage.market, stage.eca
    probe = market.checked_probe(formal_map)
    payload = stage.build_project(formal_map)
    previous = stage.STAGE.resolve() if update else None
    if previous is not None:
        if previous.parent != probe.parent or previous == probe:
            raise ValueError('Invalid previous complete stage')
        for level in market.PILOT_LEVELS:
            if row_ids(previous / 'maps' / level / eca.PILOT_TABLE) != set(stage.CARDS):
                raise ValueError(f'Expected previously staged full pack in {level}')
    changes = expected_changes(formal_map, probe, payload, previous)
    if not changes:
        return probe, None, 0
    for level in market.PILOT_LEVELS:
        target = probe / 'maps' / level / eca.PILOT_TABLE
        expected = stage.CARDS if update else eca.PILOT_ABILITIES
        if row_ids(target) != set(expected):
            raise ValueError(f'Unexpected installed card set in {level}')
    identity = (probe / 'header.project').read_bytes()
    date = datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    backup = probe.parent / f'before-complete-pack-{date}'
    backup.mkdir()
    manifest = {}
    for rel, target in changes.items():
        if target.is_file():
            saved = backup / rel
            saved.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, saved)
            manifest[rel] = hashlib.sha256(saved.read_bytes()).hexdigest()
        else:
            manifest[rel] = None
    (backup / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    written = []
    with tempfile.TemporaryDirectory(prefix='bond-ready-', dir=probe.parent) as scratch:
        staged = Path(scratch)
        stage.eca.write_payload(staged, {k: payload[k] for k in changes})
        for rel in changes:
            if market.read(staged / rel) != payload[rel]:
                raise ValueError(f'Staging readback failed: {rel}')
        market.checked_probe(formal_map)
        try:
            for rel, target in changes.items():
                if (probe / 'header.lock').exists():
                    raise RuntimeError('Test editor opened during installation')
                current = hashlib.sha256(target.read_bytes()).hexdigest() if target.is_file() else None
                if current != manifest[rel]:
                    raise RuntimeError(f'Destination changed during installation: {rel}')
                target.parent.mkdir(parents=True, exist_ok=True)
                (staged / rel).replace(target)
                written.append(rel)
            for rel, doc in payload.items():
                if market.read(probe / rel) != doc:
                    raise ValueError(f'Installed content readback failed: {rel}')
            if (probe / 'header.project').read_bytes() != identity:
                raise RuntimeError('Test project identity file changed')
            market.validate_tables({rel: market.read(probe / rel) for rel in stage.market.build_table_resources(
                formal_map, payload['maps/map3/' + eca.UNIVERSE])},
                market.market_table_id(payload['maps/map3/' + eca.UNIVERSE]), stage.CARDS)
        except Exception:
            for rel in reversed(written):
                target = changes[rel]
                if manifest[rel] is None:
                    target.unlink()
                else:
                    shutil.copy2(backup / rel, target)
            raise
    return probe, backup, len(written)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--install', action='store_true')
    mode.add_argument('--update', action='store_true', help='match the previous complete stage before patching')
    args = p.parse_args()
    probe, backup, count = install(stage.b.MAP, update=args.update)
    print(f'Test project: {probe}')
    print(f'Files installed and verified: {count}')
    print(f'Backup: {backup}')
