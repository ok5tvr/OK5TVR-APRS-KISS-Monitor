#!/usr/bin/env python3
"""Rebuild the KISS app from a separate, exact upstream checkout."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('version', choices=('v6.3.0', 'v7.0.0'))
    parser.add_argument('checkout', type=Path)
    args = parser.parse_args()
    checkout = args.checkout.resolve()
    build = next(b for b in json.loads((HERE / 'manifest.json').read_text())['builds']
                 if b['firmware'] == args.version)
    def git(*arguments):
        return subprocess.check_output(['git', '-C', str(checkout), *arguments], text=True).strip()
    if git('rev-parse', 'HEAD') != build['commit']:
        parser.error('Checkout must be at pinned commit ' + build['commit'])
    if git('status', '--porcelain', '--untracked-files=no'):
        parser.error('Checkout has tracked changes; use a separate clean checkout')
    subprocess.run(['git', '-C', str(checkout), 'apply', '--check', str(HERE / (args.version + '.patch'))], check=True)
    subprocess.run(['git', '-C', str(checkout), 'apply', str(HERE / (args.version + '.patch'))], check=True)
    app = checkout / 'App/apps/kisstnc'
    shutil.copyfile(HERE / 'test_short_ax25.py', app / 'test/test_short_ax25.py')
    for script in ('test_short_ax25.py', 'test_tnc.py'):
        subprocess.run([sys.executable, str(app / 'test' / script)], cwd=app, check=True)
    subprocess.run(['bash', 'build.sh'], cwd=app, check=True)
    import hashlib
    binary = app / 'KISSBBS.app'
    if hashlib.sha256(binary.read_bytes()).hexdigest() != build['sha256']:
        raise SystemExit('Build differs from packaged app; check compiler version')
    print('Verified:', binary)

if __name__ == '__main__':
    main()
