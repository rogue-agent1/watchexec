# watchexec

Watch files for changes and run commands. Polling-based, zero dependencies.

## Usage

```bash
# Watch Python files, run tests on change
python3 watchexec.py "*.py" -- pytest

# Watch directory with extension filter
python3 watchexec.py src/ --ext py,js -- npm test

# Watch specific file
python3 watchexec.py README.md -- cat README.md

# Run initially + clear screen before each run
python3 watchexec.py . --ext py --initial --clear -- python main.py

# Changed files available as $CHANGED_FILES or {files}
python3 watchexec.py "*.py" -- echo "changed: {files}"
```

## Features
- Polling-based (no inotify/fswatch dependency)
- Glob patterns and recursive directory watching
- Extension filtering
- Debouncing
- Auto-ignores .git, node_modules, __pycache__, etc.
- Changed files injected as env var and placeholder

## Zero dependencies. Single file. Python 3.8+.
