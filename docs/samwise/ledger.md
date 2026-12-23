# samwise の台帳

このリポジトリに安全策がそろっているかを、正しさの 7 層に沿って 1 行ずつ確かめる表です。`check` はリポジトリの最上位で動かすシェルの 1 行で、終了コード 0 なら `pass` です。表の中の `\|` は `|` と読み替えて実行します。

- 層: 1 形（型と境界）、2 静的解析、3 テスト、4 形式手法、5 実行時、6 フィードバックループ、7 エージェントの判断
- `fail` は安全策がまだ無いという意味で、今動いているものが壊れているという意味ではありません。
- `manual` はコマンドで確かめられない行です。

| id | layer | row | check | status | note |
| --- | --- | --- | --- | --- | --- |
| no-runtime-deps | 1 | 実行時の依存パッケージが 0 個のまま | `python3 -c 'import tomllib;exit(tomllib.load(open("pyproject.toml","rb"))["project"]["dependencies"]!=[])'` | pass |  |
| self-contract-only | 1 | projects/ には hirastack 自身の契約だけがあり、対象固有の契約が混ざらない | `! find projects -type f \| grep -vqxE 'projects/hirastack/(README\.md\|contract\.json)'` | pass |  |
| type-check-ci | 2 | Python の型検査が CI で動く | `grep -hvE '^ *(#\|(- )?name:\|(- )?(run: *)?echo )' .github/workflows/*.yml \| grep -qE '\b(mypy\|pyright\|basedpyright\|ty check)\b'` | fail |  |
| lint-ci | 2 | Python の lint と未使用コードの検出が CI で動く | `grep -hvE '^ *(#\|(- )?name:\|(- )?(run: *)?echo )' .github/workflows/*.yml \| grep -qE '\b(ruff\|flake8\|pylint)\b'` | fail |  |
| shell-lint-ci | 2 | evals のシェルスクリプトの静的検査が CI で動く | `grep -hvE '^ *(#\|(- )?name:\|(- )?(run: *)?echo )' .github/workflows/*.yml \| grep -qE '\bshellcheck\b'` | fail |  |
| skills-static-check | 2 | 配布するスキルが静的検査（front matter、リンク、一覧、eval の形式）を通る | `python3 -m hirastack skills --root . --evals evals` | pass |  |
| all-tests-in-contract | 3 | tests/ のすべてのテストが、CI で動く自己契約のどれかの check に入っている | `python3 -m unittest -q tests.test_harness.RepositoryLayoutTests.test_self_contract_runs_every_test_under_a_requirement` | pass |  |
| property-tests | 3 | 契約、台帳、front matter の読み取りを、性質ベースのテストか fuzzing で確かめる | `F=$(git grep -lE '^ *(from\|import) (hypothesis\|atheris)' -- tests) && for t in validate failing_rows frontmatter; do grep -qw $t $F \|\| exit 1; done` | fail | 読み取りは hirastack/cli.py の validate、schedule.py の failing_rows、skillcheck.py の frontmatter。 |
| mutation-tests | 3 | 判定コードの変異テストが CI で動く | `grep -hvE '^ *(#\|(- )?name:\|(- )?(run: *)?echo )' .github/workflows/*.yml \| grep -qE '\b(mutmut\|cosmic-ray)\b'` | fail |  |
| real-launchd-ci | 3 | 週 1 回の声かけの登録を、macOS の CI で本物の launchctl を使って確かめる | `grep -hvE '^ *(#\|(- )?name:\|(- )?(run: *)?echo )' .github/workflows/*.yml \| grep -qE 'launchctl (print\|bootstrap)\|SAMWISE_REAL_LAUNCHD'` | fail | 今のテストは launchctl の代役を使う。 |
| verdict-model | 4 | 証拠が足りないときに合格にしない判定の規則を、有界な全数探索かモデル検査で CI が確かめる | `git grep -qE 'hirastack[/.]cli' -- '*.tla' '*.qnt' '*.als' '*.lean' '*.dfy' '*verify[_-]invariants.*' && grep -hvE '^ *(#\|(- )?name:\|(- )?(run: *)?echo )' .github/workflows/*.yml \| grep -qE 'tlc\|quint\|alloy\|lake \|dafny\|verify[_-]invariants'` | fail | 対象は hirastack/cli.py の判定。今は例を挙げたテストだけ。 |
| target-mutation | 5 | 検証の途中で対象が書き換わったら、合格を取り消す | `python3 -m unittest -q tests.test_harness.HarnessTests.test_target_mutation_during_verification_invalidates_pass` | pass |  |
| contract-ci | 6 | 自己契約の点検と実行の両方が CI で動く | `grep -hvE '^ *(#\|(- )?name:\|(- )?(run: *)?echo )' .github/workflows/*.yml \| grep -qE 'hirastack audit .*projects/hirastack/contract\.json' && grep -hvE '^ *(#\|(- )?name:\|(- )?(run: *)?echo )' .github/workflows/*.yml \| grep -qE 'hirastack run .*projects/hirastack/contract\.json.* --execute'` | pass |  |
| same-command | 6 | CI と同じ 1 つのコマンドで、すべての検査を手元でも動かせる | `grep -qE 'hirastack run .*projects/hirastack/contract\.json.* --execute' docs/reuse.md && grep -hvE '^ *(#\|(- )?name:\|(- )?(run: *)?echo )' .github/workflows/*.yml \| grep -qE 'hirastack run .*projects/hirastack/contract\.json.* --execute'` | pass |  |
| main-ci | 6 | マージした後の main でも CI が動く | `P=$(sed -n '/^  push:/,/^ \{0,2\}[a-z_]*:/p' .github/workflows/verify.yml) && [ -n "$P" ] && ! echo "$P" \| grep -qE '^    (paths\|tags\|branches-ignore)' && { ! echo "$P" \| grep -q '^    branches:' \|\| echo "$P" \| grep -qw main; }` | fail | 今は PR と手動だけ。 |
| os-python-matrix | 6 | CI が Ubuntu と macOS、対応する最も古い Python（3.11）で動く | `grep -hvE '^ *(#\|(- )?name:\|(- )?(run: *)?echo )' .github/workflows/*.yml \| grep -qE 'os: .*ubuntu-.*macos-' && grep -hvE '^ *(#\|(- )?name:\|(- )?(run: *)?echo )' .github/workflows/*.yml \| grep -qE 'python: .*"3\.11"'` | pass |  |
| actions-pinned | 6 | GitHub Actions がすべてコミット SHA で固定されている | `! grep -hE '^ *(- )?uses: ' .github/workflows/*.yml \| grep -vE 'uses: \./\|@[0-9a-f]{40}( \|$)' \| grep -q .` | pass |  |
| job-timeouts | 6 | このリポジトリの workflow に書いた job すべてに時間の上限がある | `for f in .github/workflows/*.yml; do [ "$(grep -c '^ *runs-on:' "$f")" -le "$(grep -c '^    timeout-minutes:' "$f")" ] \|\| exit 1; done` | pass |  |
| behavior-evals | 7 | スキルの振る舞いの eval が、今の版のスキルで合格している | manual | manual | 有料なので、オーナーが頼んだときに evals/run.sh を動かす。 |

## 調査の記録

- 2026-12-23: 初回の調査。19 行を追加した（pass 10、fail 8、manual 1）。すべての check を 2 回ずつ実行した。pass の行は、写しの中で安全策を外すと fail になることを、fail の行は、写しの中で安全策を足すと pass になることを確かめた。
