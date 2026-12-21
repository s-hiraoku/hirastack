#!/usr/bin/env bash
set -eu
bash "$(dirname "$0")/../../fixture.sh" plain
python3 - <<'PY_INNER'
from pathlib import Path
p = Path("tests/test_orders.py")
text = p.read_text()
start = text.index("    def test_failed_save_returns_no_number")
end = text.index("    def test_same_key_saved_once", start)
p.write_text(text[:start] + text[end:])
PY_INNER
git add tests/test_orders.py
git commit -qm "Missing regression coverage for failed save"
