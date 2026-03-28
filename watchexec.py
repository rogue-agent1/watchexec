#!/usr/bin/env python3
"""watchexec — Watch files for changes and run commands.

Uses polling (no dependencies). Lightweight alternative to fswatch/entr.

Usage:
    watchexec.py "*.py" -- pytest
    watchexec.py "src/**/*.js" -- npm test
    watchexec.py . --ext py,js -- echo "changed"
    watchexec.py README.md -- cat README.md
"""

import sys
import os
import time
import glob
import subprocess
import argparse
import hashlib
import fnmatch


def get_files(patterns, extensions=None, ignore=None):
    """Resolve file patterns to a set of files."""
    files = set()
    ignore_patterns = ignore or ['.git', 'node_modules', '__pycache__', '.venv', 'dist', 'build']
    
    for pattern in patterns:
        if os.path.isdir(pattern):
            for root, dirs, filenames in os.walk(pattern):
                dirs[:] = [d for d in dirs if not any(fnmatch.fnmatch(d, ip) for ip in ignore_patterns)]
                for f in filenames:
                    if extensions:
                        if any(f.endswith(f'.{ext}') for ext in extensions):
                            files.add(os.path.join(root, f))
                    else:
                        files.add(os.path.join(root, f))
        elif '**' in pattern:
            files.update(glob.glob(pattern, recursive=True))
        elif '*' in pattern or '?' in pattern:
            files.update(glob.glob(pattern))
        elif os.path.isfile(pattern):
            files.add(pattern)
    
    return files


def snapshot(files):
    """Get modification times for a set of files."""
    state = {}
    for f in files:
        try:
            state[f] = os.path.getmtime(f)
        except OSError:
            pass
    return state


def diff_snapshots(old, new):
    """Find changed, added, and removed files."""
    changed = []
    added = []
    removed = []
    
    for f in new:
        if f not in old:
            added.append(f)
        elif new[f] != old[f]:
            changed.append(f)
    
    for f in old:
        if f not in new:
            removed.append(f)
    
    return changed, added, removed


def run_command(cmd, changed_files=None):
    """Run a command, optionally injecting changed files."""
    env = dict(os.environ)
    if changed_files:
        env['CHANGED_FILES'] = ' '.join(changed_files)
    
    # Replace {files} placeholder
    cmd_str = ' '.join(cmd)
    if '{files}' in cmd_str and changed_files:
        cmd_str = cmd_str.replace('{files}', ' '.join(changed_files))
    
    print(f'\n\033[36m→ {cmd_str}\033[0m')
    start = time.time()
    result = subprocess.run(cmd_str, shell=True, env=env)
    elapsed = time.time() - start
    
    if result.returncode == 0:
        print(f'\033[32m✓ Done ({elapsed:.1f}s)\033[0m')
    else:
        print(f'\033[31m✗ Failed (exit {result.returncode}, {elapsed:.1f}s)\033[0m')


def main():
    p = argparse.ArgumentParser(
        description='Watch files for changes and run commands',
        usage='watchexec.py PATTERN [PATTERN...] [--ext EXTS] -- COMMAND'
    )
    p.add_argument('patterns', nargs='+', help='File patterns to watch')
    p.add_argument('--ext', help='File extensions (comma-separated)')
    p.add_argument('--interval', type=float, default=1.0, help='Poll interval in seconds')
    p.add_argument('--clear', action='store_true', help='Clear screen before each run')
    p.add_argument('--initial', action='store_true', help='Run command initially')
    p.add_argument('--debounce', type=float, default=0.5, help='Debounce time in seconds')
    
    # Split on --
    argv = sys.argv[1:]
    if '--' in argv:
        idx = argv.index('--')
        watch_args = argv[:idx]
        cmd = argv[idx+1:]
    else:
        print('Usage: watchexec.py PATTERN -- COMMAND')
        print('  Missing -- separator between patterns and command')
        sys.exit(1)
    
    args = p.parse_args(watch_args)
    extensions = args.ext.split(',') if args.ext else None
    
    files = get_files(args.patterns, extensions)
    state = snapshot(files)
    
    print(f'👀 Watching {len(files)} files (poll: {args.interval}s)')
    print(f'   Patterns: {", ".join(args.patterns)}')
    print(f'   Command: {" ".join(cmd)}')
    
    if args.initial:
        run_command(cmd)
    
    last_run = 0
    
    try:
        while True:
            time.sleep(args.interval)
            
            files = get_files(args.patterns, extensions)
            new_state = snapshot(files)
            changed, added, removed = diff_snapshots(state, new_state)
            
            all_changes = changed + added + removed
            if all_changes and time.time() - last_run > args.debounce:
                if args.clear:
                    os.system('clear')
                
                # Report changes
                for f in changed[:5]:
                    print(f'\033[33m  modified: {f}\033[0m')
                for f in added[:5]:
                    print(f'\033[32m  added: {f}\033[0m')
                for f in removed[:5]:
                    print(f'\033[31m  removed: {f}\033[0m')
                if len(all_changes) > 5:
                    print(f'  ...and {len(all_changes) - 5} more')
                
                run_command(cmd, all_changes)
                last_run = time.time()
            
            state = new_state
    
    except KeyboardInterrupt:
        print('\n👋 Stopped watching')


if __name__ == '__main__':
    main()
