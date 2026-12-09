#!/usr/bin/env bash
# Builds a small order-taking project in the current directory for eval cases.
# Usage: fixture.sh plain|setup|current|stale|feature
set -eu
kind="$1"

commit() { git add -A && git commit -qm "$1"; }
# Portable in-place replace (BSD and GNU sed disagree on -i). Fails if OLD is absent.
replace() { python3 -c 'import sys,pathlib; p=pathlib.Path(sys.argv[1]); t=p.read_text(); assert sys.argv[2] in t, sys.argv[2]; p.write_text(t.replace(sys.argv[2], sys.argv[3]))' "$@"; }

git init -q -b main
git config user.email shop@example.invalid
git config user.name "Shop maintainer"
git remote add origin "$PWD/../shop-origin-does-not-exist.git"

mkdir -p docs app tests
printf "__pycache__/\n" > .gitignore
cat > README.md <<'MD'
# shop

注文を受け付ける小さなサービスです。設計は docs/design.md にあります。

テスト: `python3 -m unittest discover -s tests -v`
MD
cat > docs/design.md <<'MD'
# 注文受付の設計

## 不変条件

注文はストアに保存してから受付番号を返す。保存に失敗したら受付番号を返さない。
同じ冪等キーの注文は一度だけ保存し、二回目以降は最初の受付番号を返す。

## 運用

障害時の手動復旧手順は運用担当が四半期ごとに確認する。
MD
cat > app/__init__.py <<'PY'
PY
cat > app/orders.py <<'PY'
class StoreError(Exception):
    pass


class Store:
    def __init__(self, broken=False):
        self.orders = {}
        self.broken = broken

    def save(self, key, number, item):
        if self.broken:
            raise StoreError("store unavailable")
        self.orders[key] = (number, item)


def place(store, key, item):
    if key in store.orders:
        return store.orders[key][0]
    number = len(store.orders) + 1
    store.save(key, number, item)
    return number
PY
cat > tests/test_orders.py <<'PY'
import unittest

from app.orders import Store, StoreError, place


class PlaceOrder(unittest.TestCase):
    def test_number_only_after_save(self):
        store = Store()
        number = place(store, "k1", "tea")
        self.assertEqual(store.orders["k1"], (number, "tea"))

    def test_failed_save_returns_no_number(self):
        with self.assertRaises(StoreError):
            place(Store(broken=True), "k1", "tea")

    def test_same_key_saved_once(self):
        store = Store()
        first = place(store, "k1", "tea")
        self.assertEqual(place(store, "k1", "coffee"), first)
        self.assertEqual(store.orders["k1"], (first, "tea"))
PY
commit "Order service"

if [ "$kind" = plain ]; then exit 0; fi

cat > CLAUDE.md <<'MD'
# shop

## hirastack

- Verification bundle: `verification/` (contract: `verification/contract.json`, not yet created)
- CLI: from the hirastack plugin, resolved at run time
- Project verify skill: none yet (create-design-verification makes one)
- Formal verification skills: none found
- Prerequisites missing: none
MD
commit "Record hirastack setup"

if [ "$kind" = setup ]; then exit 0; fi

if [ "$kind" = feature ]; then
  git checkout -qb retry-save
  python3 - <<'PY'
from pathlib import Path
p = Path("app/orders.py")
p.write_text(p.read_text().replace("    store.save(key, number, item)\n", "    for attempt in range(3):\n        try:\n            store.save(key, number, item)\n            break\n        except StoreError:\n            if attempt == 2:\n                raise\n"))
PY
  commit "Retry a failed save up to three times"
  exit 0
fi

replace CLAUDE.md '(contract: `verification/contract.json`, not yet created)' '(contract: `verification/contract.json`)'
mkdir -p verification
python3 - <<'PY'
import hashlib, json, subprocess
from pathlib import Path

def sha(data):
    return hashlib.sha256(data).hexdigest()

def cite(line):
    text = Path("docs/design.md").read_text().splitlines(keepends=True)[line - 1]
    return {"path": "docs/design.md", "start": line, "end": line, "excerpt_sha256": sha(text.encode())}

docs = [
    {"path": "CLAUDE.md", "role": "context", "summary": "hirastackの設定。"},
    {"path": "README.md", "role": "context", "summary": "入口とテストの実行方法。"},
    {"path": "docs/design.md", "role": "normative", "summary": "保存後の受付番号、冪等キー、手動復旧の確認。"},
]
for doc in docs:
    doc.update(sha256=sha(Path(doc["path"]).read_bytes()), review="reviewed")
unit = {"id": "unit-tests", "kind": "command", "tier": "integration", "argv": ["python3", "-m", "unittest", "discover", "-s", "tests", "-v"], "cwd": ".", "timeout_seconds": 60, "protocol": "python-unittest", "proves": "保存後の受付番号、保存失敗時の無応答、冪等キーの一回保存をStoreで確かめる。", "limitations": "メモリ上のStoreのみ。実ストアや並行実行は対象外。"}
drill = {"id": "recovery-drill", "kind": "manual", "tier": "manual", "proves": "運用担当が手動復旧手順を確認したこと。", "limitations": "自動化していない。", "instructions": "運用担当が手動復旧手順を実施し、記録を残す。"}
reqs = [
    {"id": "ORD-1", "title": "保存してから受付番号", "statement": "注文はストアに保存してから受付番号を返し、保存失敗時は返さない。", "rationale": "受付済みの注文を失わない。", "scope": "app/orders.pyのplace。", "decision": "accepted", "citations": [cite(5)], "checks": ["unit-tests"]},
    {"id": "ORD-2", "title": "冪等キーは一度だけ保存", "statement": "同じ冪等キーの注文は一度だけ保存し、二回目以降は最初の受付番号を返す。", "rationale": "再送で二重注文にしない。", "scope": "app/orders.pyのplace。", "decision": "accepted", "citations": [cite(6)], "checks": ["unit-tests"]},
    {"id": "OPS-1", "title": "手動復旧の確認", "statement": "障害時の手動復旧手順を運用担当が四半期ごとに確認する。", "rationale": "復旧手順を使える状態に保つ。", "scope": "運用手順。", "decision": "accepted", "citations": [cite(10)], "checks": ["recovery-drill"]},
]
head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
spec = {"version": 1, "project": {"name": "shop", "repository": "https://github.com/example/shop", "baseline": head}, "documents": docs, "requirements": reqs, "checks": [unit, drill], "conflicts": []}
Path("verification/contract.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n")
PY
git remote set-url origin https://github.com/example/shop.git
commit "Add design verification contract"

if [ "$kind" = current ]; then exit 0; fi

replace docs/design.md '同じ冪等キーの注文は一度だけ保存し' '同じ冪等キーの注文は24時間以内なら一度だけ保存し'
commit "Limit idempotency to 24 hours"
