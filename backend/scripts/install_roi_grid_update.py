"""Install the accompanying zipapp with backups and rollback; no schema migration."""
from pathlib import Path
from datetime import datetime
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--target', default='/data/mosquito/app/v2.2')
    parser.add_argument('--backup-root', default='/data/mosquito/backups')
    parser.add_argument('--no-restart', action='store_true')
    args = parser.parse_args()
    target = Path(args.target).resolve()
    with zipfile.ZipFile(sys.argv[0]) as archive:
        manifest = json.loads(archive.read('manifest.json'))
        payloads = {}
        for name, digest in manifest.items():
            destination = (target / name).resolve()
            if not destination.is_relative_to(target) or not destination.is_file():
                raise SystemExit(f'Missing or invalid target: {name}; no changes made.')
            data = archive.read('payload/' + name)
            if hashlib.sha256(data).hexdigest() != digest:
                raise SystemExit(f'Checksum mismatch: {name}; no changes made.')
            if name.endswith('.py'):
                compile(data, name, 'exec')
            payloads[name] = data
    backup = Path(args.backup_root) / ('roi-grid-' + datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    for name in payloads:
        saved = backup / name
        saved.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(target / name, saved)
    services = ['mosquito-api', 'mosquito-worker']
    def restart():
        if not args.no_restart:
            subprocess.run(['systemctl', 'restart', *services], check=True)
            for service in services:
                subprocess.run(['systemctl', 'is-active', '--quiet', service], check=True)
    try:
        for name, data in payloads.items():
            (target / name).write_bytes(data)
        restart()
    except Exception:
        for name in payloads:
            shutil.copy2(backup / name, target / name)
        restart()
        raise
    print(f'Installed {len(payloads)} files. Backup: {backup}')
    print('Refresh the browser with Ctrl+Shift+R. P: pen; H/Space: hand; Alt+start drawing: subtract; click first point: close.')


if __name__ == '__main__':
    main()
