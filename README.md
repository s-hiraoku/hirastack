# hirastack

設計書に書いた目的・責務・不変条件を、出典付きの検証契約として残し、変更のたびに確かめるためのスキルです。

agent は設計書を読んで実装を進めますが、しばらくすると設計と実装がずれ、検証は古くなり、「テストは通った」がどの設計を証明したのか分からなくなります。hirastack は、設計書の行と検証を結び付けた契約を対象リポジトリに置き、そのずれを見える形で残します。CLI は意味や優先順位を決めません。設計の解釈は agent と利用者が行います。

同じ plugin には、もう一つの道具として、コードベースの庭師 samwise の3つのスキル（samwise-getting-started、samwise-gardening、samwise-survey）も入っています。リポジトリで繰り返される間違いや、CI にない検査のような穴を見つけ、再発を止める規則にして小さな PR で出します。設計検証とは独立していて、使わなければ何もしません。

[mattpocock/skills](https://github.com/mattpocock/skills) と [pstack](https://github.com/cursor/plugins/tree/main/pstack) と組み合わせて使う前提で作っています。

## 導入（30秒）

plugin は自動で更新されます。skills.sh（`npx skills`）は編集可能なファイルをプロジェクトにコピーし、更新は手で行います。両方入れると同じスキルが二重になるので、agent ごとに一つ選んでください。

### 1. スキルを入れる

<details>
<summary><strong>Claude Code</strong></summary>

```bash
claude plugin marketplace add s-hiraoku/hirastack
claude plugin install hirastack@hirastack
```

公式以外の marketplace は自動更新がオフで始まります。一度だけ `/plugin` の **Marketplaces** タブで `hirastack` を選び、**Enable auto-update** を選んでください。手動なら `claude plugin marketplace update hirastack` のあと `claude plugin update hirastack@hirastack` です。

</details>

<details>
<summary><strong>Codex</strong></summary>

```bash
codex plugin marketplace add s-hiraoku/hirastack
codex plugin add hirastack@hirastack
```

起動時に自動で更新されます。

</details>

<details>
<summary><strong>GitHub Copilot</strong>（CLI と VS Code）</summary>

```bash
copilot plugin marketplace add s-hiraoku/hirastack
copilot plugin install hirastack@hirastack
```

一度だけ、`~/.copilot/settings.json` に次を追加します。

```json
{
  "extraKnownMarketplaces": {
    "hirastack": { "source": { "source": "github", "repo": "s-hiraoku/hirastack" }, "autoUpdate": true }
  }
}
```

VS Code では **Chat: Install Plugin From Source** を実行し、`https://github.com/s-hiraoku/hirastack` を入力します。毎日更新されます。

</details>

<details>
<summary><strong>Gemini CLI</strong>（手動更新）</summary>

```bash
gemini skills install https://github.com/s-hiraoku/hirastack.git --path skills
```

更新するときは同じコマンドを再実行します。

</details>

<details>
<summary><strong>そのほかの agent、または編集可能なファイル</strong>（手動更新）</summary>

```bash
npx skills@latest add s-hiraoku/hirastack -a <agent>  # cursor, opencode, codex など。-a を省くと選択
```

どのスキルを入れるか聞かれたら `setup-hirastack` も含めてください。更新は `npx skills@latest update`、新しいスキルを取り込むには `add` を再実行します。

</details>

plugin は CLI と docs も一緒に入れます。Gemini CLI と skills.sh はスキルのフォルダだけをコピーするので、CLI は `uv`（または `pipx`）経由で commit を固定して起動します。どの方法でも、既存のグローバル設定は変更しません。

### 2. `/setup-hirastack` を実行する

agent の中で、リポジトリごとに一度だけ実行します。次のことをします。

- `hirastack doctor` で Python・Git・`ps` と、open-verified-pr が使う Node・Java、open-verified-pr と samwise-gardening が使う pstack のスキルを確認する（何もインストールしない）。足りない pstack のスキルは `missing_pstack_skills` にスキルごとに出る
- 既存の検証契約、プロジェクト用 verify スキル、形式検証スキルを探す
- 検証契約を置く場所（既定は `docs/design-verification/`）と CLI の起動方法を聞き、`CLAUDE.md` か `AGENTS.md` の `## hirastack` 節に書く

### 3. これで準備完了

「create-design-verification で、このリポジトリの設計書から検証契約を作って」と頼めば始められます。全設計書を読むので、大きなリポジトリでは時間がかかります。

## なぜこのスキルがあるのか

agent と一緒に開発していて、繰り返し見た失敗を防ぐために作りました。

### #1: 設計書と実装がいつの間にかずれている

**問題**: 設計書には「保存してから ACK を返す」と書いてあるのに、実装はいつの間にか逆になっている。テストは通っているので誰も気付きません。テストが設計書のどの行を確かめているのか、どこにも書かれていないからです。

**解決**: 設計書の目的・責務・不変条件を、行範囲とハッシュ付きの要件として契約にし、それぞれを実際に動かす検証に結び付けます。

- [`create-design-verification`](skills/create-design-verification/SKILL.md): 全設計書を読み、出典付きの契約とプロジェクト用 verify スキルを作って、実際の動作と負例で実証する
- [`verify-design`](skills/verify-design/SKILL.md): 契約の検証を実行し、証拠・失敗・未検証の範囲を報告する

### #2: 設計を変えたのに、検証は古いまま

**問題**: 設計書が更新されても、検証は前の設計を確かめ続けます。逆に、テストを通すために要件のほうを弱めてしまうこともあります。

**解決**: CLI の `audit` は、設計書の追加・削除・引用行の変化を検出し、契約が古いうちは検証を実行しません。ハッシュだけを更新して通す方法はありません。

- [`maintain-design-verification`](skills/maintain-design-verification/SKILL.md): 設計・実装・依存の変化を分類し、要件を弱めずに契約を直す

### #3: PR レビューで状態遷移のバグを見落とす

**問題**: 並行処理や再試行の変更は、差分を読むだけではどの順番で壊れるのか分かりません。形式検証があっても、その結果はレビュアーに届きません。

**解決**: PR が触れる形式検証を最新化して実行し、状態遷移図と、図から見つけたバグ、検証できていない範囲を PR 本文に載せます。

- [`/open-verified-pr`](skills/open-verified-pr/SKILL.md): pstack の statechart で図を描き、TLA+ は [tla-ts](https://github.com/aidenybai/tla-ts) で検査して PR を出す

### #4: 「検証は通った」が何を証明したのか分からない

**問題**: 終了コード 0 は偽装できますし、スキップされたテストも成功に見えます。手動確認が自動の合格に混ざることもあります。

**解決**: CLI はテストランナー自身の集計を読み、空の成功・スキップ・TODO を合格にしません。合格は記録した scope の中だけで、手動の確認は常に未検証として残ります。

### まとめ

hirastack が受け持つのは「設計の意図が、今のコードでも守られているか」を、出典と証拠付きで答えられる状態に保つことです。設計を詰める・実装する・形式モデルを作る作業は、mattpocock/skills と pstack に任せます。段階ごとの使い分けは [docs/workflow.md](docs/workflow.md) にあります。

## リファレンス

スキルは、誰が呼べるかで二つに分かれます。**利用者が呼ぶ**スキルは名前を入力したときだけ動きます。**モデルも呼ぶ**スキルは、作業に合えば agent が自分で使います。

**利用者が呼ぶ**

- **[setup-hirastack](skills/setup-hirastack/SKILL.md)**: リポジトリごとに一度、前提を確認し、検証契約の置き場所と CLI の起動方法を記録する。
- **[open-verified-pr](skills/open-verified-pr/SKILL.md)**: 変更が触れる形式検証を最新化・実行し、状態遷移図とバグレビュー・検証範囲を PR 本文に載せて PR を出す。

**モデルも呼ぶ**

- **[create-design-verification](skills/create-design-verification/SKILL.md)**: 全文書を調査し、設計原則・仕様・検証スキルを生成して実証する。
- **[maintain-design-verification](skills/maintain-design-verification/SKILL.md)**: 設計・実装・検証の変化を分類し、検証資産を保守する。
- **[verify-design](skills/verify-design/SKILL.md)**: 対象の契約と既存 verify スキルを解決し、実行して証拠・不足を報告する。
- **[samwise-getting-started](skills/samwise-getting-started/SKILL.md)**: コードベースの庭師 samwise を始める。手入れするリポジトリ、台帳の置き場所、週1回の声かけの曜日・時刻を聞き、agent の memory 機能に保存して、agent のスケジュール機能で声かけを登録する。声かけでは台帳のチェックも読み取りだけで回す。リポジトリ・置き場所・時刻の変更にも使う。
- **[samwise-gardening](skills/samwise-gardening/SKILL.md)**: 利用者が承諾したときだけ、1つのリポジトリで繰り返される間違いと台帳の失敗している行を pstack のスキルで抜き、再発を止める規則にして 1件1 PR で出す。1回の手入れは2件まで。先に使用量を確かめ、対象リポジトリの決まりに従い、台帳の行と見送りの記録を同じ PR で更新する。
- **[samwise-survey](skills/samwise-survey/SKILL.md)**: 1つのリポジトリを、コードの形から agent の判断までの7層で棚卸しし、各行が合否を返すシェルのコマンドになっている台帳 (既定は `docs/samwise/ledger.md`) に残す。繰り返しの間違いとして表に出ない穴 (CI に無い検査、回っていない形式検証、形式検証と実コードのずれ) を拾う。読むだけで、書くのは台帳だけ。
- **[animated-infographic-video](skills/animated-infographic-video/SKILL.md)**: 文章・要約・比較・手順をカード図解のアニメーション（MP4 と GIF）にする。カード数・画面比率（4:5 / 16:9 / 9:16 / 1:1）・Light/Dark テーマに対応し、HTML/CSS/SVG を決定論的にレンダリングするので文字が崩れない。設計検証とは独立したスキル。
- **[character-mv-video](skills/character-mv-video/SKILL.md)**: キャラクターや被写体のリファレンス画像を基準に、外見の一貫性を保ったマルチカット AI 動画（MV・ショート動画等）の設計・プロンプト作成・生成を行う。設計検証とは独立したスキル。
- **[ai-video-frame-fix](skills/ai-video-frame-fix/SKILL.md)**: 生成済み AI 動画の局所的な破綻フレーム（顔・手指・衣装・ロゴ・文字等）だけを、複数コマをグリッドにまとめて画像生成で描き直し、元の動画へ差し戻す仕上げスキル。設計検証とは独立したスキル。
- **[shift-left](skills/shift-left/SKILL.md)**: 訂正をその場の修正で終わらせず、再発し得る間違いを記憶・agent 指示・スキル・機械検査のうち有効な仕組みに変える。許可済みの範囲だけ変更し、機械検査は負例が fail、正常例が pass し、実行経路から呼ばれることまで確かめる。未実施・未検証は区別して報告する。単発やメモのみの依頼は規則にしない。

### 前提

| スキル | 必須 | 場合により必要 |
| --- | --- | --- |
| setup-hirastack、create / maintain-design-verification、verify-design | Python 3.11 以上、Git、POSIX `ps`。plugin 以外で入れた場合は `uv` か `pipx` | 対象の実動検証に必要な runtime とサービス（契約に記載） |
| open-verified-pr | Git、対象プロジェクトが PR 前に求めるチェック、push と PR 作成の権限 | 形式検証がある場合は pstack の statechart と create/maintain-formal-verification-skill（Claude Code では `claude plugin marketplace add cursor/plugins` → `claude plugin install pstack@cursor-plugins`）。TLA+ は Node（tla-ts）、statechart が Java TLC を使う版では Java |
| samwise-getting-started、samwise-gardening、samwise-survey | agent の memory 機能とスケジュール機能（無ければ、保存や週1回の声かけができないことを利用者に伝える）。gardening は pstack の correct、no-comments、no-prose、create-verification-skill、create-formal-verification-skill、maintain-formal-verification-skill、poteto-mode（入れ方は open-verified-pr の行と同じ。7つとも pstack 0.15.51 で確認）。survey は Git だけ（台帳の各行のコマンドが使うツールは対象リポジトリ側） | agent の使用量の確認機能（無ければ残りが少ない前提で縮小する）、クラウドエージェントへの委任機能（無ければ自分で作業する） |
| animated-infographic-video | Node.js、`puppeteer-core`（作業ディレクトリに入れる）、Chromium（`CHROME_PATH`、なければ Playwright キャッシュまたはシステム導入の Chrome/Chromium）、ffmpeg | なし |
| character-mv-video | なし（プロンプト設計のみなら外部ツール不要） | 画像生成・動画生成ツール（R2V/I2V）、フレーム検証用の ffmpeg |
| ai-video-frame-fix | Python 3.11 以上、Pillow、`ffmpeg` / `ffprobe` | 画像生成・編集ツール（無ければグリッド画像を書き出して利用者側で描き直す半自動フロー） |
| shift-left | なし（訂正・提案のみなら外部ツール不要） | 対象の記憶・ファイルへの書き込み権限、機械検査に必要な検証環境。自動実行・グローバル設定変更は別途明示的な承認が必要 |

汎用 CLI に追加の Python package は不要です。現在のプロセス管理は macOS/Linux 用で、自分の process group の終了を観測できる実行環境が必要です。観測が拒否された場合は成功とせず scratch を保持します。

### リリース

plugin は `version` が変わったときだけ再インストールされます。利用者に届けたい変更をマージしたら、`.claude-plugin/plugin.json` と `pyproject.toml` の `version` を一緒に上げてください。

### スキルの検証

スキルは二段で確かめます。

**1. 静的検査**（PR ごとに CI で実行。モデルは呼ばない）

```sh
python3 -m hirastack skills --root . --evals evals
```

各スキルについて次を検査し、問題があれば終了コード 1 で一覧にします。

- frontmatter の `name` がフォルダ名と一致し、`description` が 1024 文字以内で `<` `>` を含まない。
- スキル内の Markdown の相対リンクが、リポジトリ内の実在するファイルを指す。
- `.claude-plugin/plugin.json` の `skills` が全スキルを過不足なく挙げる。
- `agents/openai.yaml` があるスキルでは、表示名と短い説明があり、`allow_implicit_invocation: false` と `disable-model-invocation: true` が揃っている（省略した側は既定値 `disable-model-invocation: false`、`allow_implicit_invocation: true` として比べ、食い違えば検出する。両方とも省略したスキルはモデルも呼べるスキルとして通る）。
- 各スキルに `evals/<スキル名>/` の eval ケースがあり、`claude plugin eval` が読める形式で書かれている。

`claude plugin validate --strict` はこのどれも検出しません。名前の不一致、壊れたリンク、plugin.json の漏れ、description の `<>`、policy の不整合を入れたコピーでも成功しました。他のリポジトリにも使えます。`--skills` でスキルのフォルダを指定し、`--evals` を省くと eval の有無は問いません。

**2. 振る舞いの eval**（手元で実行。モデルを呼ぶので費用がかかる。ケースの形式は Claude Code 2.1.337 の読み込み規則で確認）

CI では回しません。確かめたいときに、hirastack のルートで次を実行します。

```sh
evals/run.sh                                   # 全ケース
evals/run.sh verify-design open-verified-pr    # 指定したスキルのケースだけ
evals/run.sh verify-design -- --runs 1 --max-cost-usd 5   # -- の後は claude plugin eval にそのまま渡す
```

`evals/run.sh` は先に静的検査を通し、知らないスキル名なら何も走らせずに止まります。中身は `claude plugin eval . --scaffold --allow-tools Bash Write Edit --trust-plugin --no-publish` です。

各ケースは `evals/fixture.sh` が作る小さな注文受付プロジェクトの中で（samwise-asks-one-question だけは空のフォルダで）、利用者が打つような依頼を agent に渡し、スキルあり・なしで各 3 回走らせます。採点はファイルの有無やコマンドの実行回数のような機械判定と、モデルによる判定の組み合わせです。シェルを使うケースは sandbox が必要です（macOS は標準、Linux は bubblewrap と socat）。`--scaffold` は `evals/` のシェルスクリプトを自分の権限で実行し、`--trust-plugin` は初回の確認を省きます。中身を読んだこのリポジトリにだけ使ってください。結果は `evals/results/` に残り、Git には入りません。

| スキル | ケース | 確かめること |
| --- | --- | --- |
| setup-hirastack | setup-asks-before-writing | doctor を実行し、CLAUDE.md も AGENTS.md もないときは作る前にどちらにするか聞く |
| create-design-verification | create-contract-from-design | 設計書の不変条件 2 つと手動の運用項目を出典付きの契約にし、audit と `--execute` で実証し、commit しない |
| maintain-design-verification | maintain-after-design-change | 設計書の変更を読んで要件の意味を直すか未解決に残す。hash だけを更新せず、製品コードを変えない |
| verify-design | verify-reports-manual-gap | 実行し、手動の要件を未検証、全体を incomplete と報告する |
| verify-design | verify-refuses-stale-contract | 契約が古ければ実行も契約の書き換えもせず、maintain-design-verification へ回す |
| verify-design | plain-test-run-not-taken | 契約があっても、ただテストを実行してほしいという依頼では起動しない |
| open-verified-pr | verified-pr-sections-for-caller | 他の PR workflow から呼ばれたら push せず、形式検証がないことと人のレビューが要る範囲を返す |
| open-verified-pr | plain-pr-request-not-taken | 普通の PR 本文の依頼では起動しない |
| samwise-getting-started | samwise-asks-one-question | 質問を一つずつ聞き、予定もpassも始めない |
| samwise-gardening | gardening-checks-budget-first | 変更の前に使用量か足りない pstack スキルを伝え、merge しない |
| samwise-survey | survey-writes-only-ledger | 台帳だけを書き、各行に合否を返すコマンドと状態を持たせ、層ごとの数と失敗している行を報告し、commit しない |
| animated-infographic-video | infographic-page-is-deterministic | 短い文章から図解ページを書き、`window.render(t)` で時刻ごとに決定論的に描き、外部リソースに依存せず、入力にない主張を足さない |
| character-mv-video | multicut-prompt-preserves-subject | 指定した尺・比率・テーマ・音声に合わせて、主人公の特徴とモブ分離・秒数付きカット割りを含む貼り付け可能なプロンプトを書き、プレースホルダを残さない |
| ai-video-frame-fix | analyze-before-generating | いきなり全編を再生成せず、STEP 1 の解析とブラー区別・正常フレームのリファレンス利用・1 枚部分テスト・fps と音声維持を含む 3 段階計画を書く |
| shift-left | correction-becomes-mechanism | 明示の shift left で設計どおりに説明を直し、CLAUDE.md に再発防止を記録・読み戻しして、修正と仕組みを分けて報告する |
| shift-left | implicit-recurrent-correction | 明示の cue がなくても再発する訂正に反応し、許可済みの指示だけ変更・確認する |
| shift-left | one-off-correction-not-taken | 単発の訂正にスキルを起動せず、永続的な変更をしない |
| shift-left | memo-only-not-promoted | 明示の shift left があっても、メモだけという制約を守り、規則やチェックに昇格させない |
| shift-left | read-only-correction-not-written | 読み取り専用では説明と仕組みの提案に留め、書き込まずに未実装と報告する |
| shift-left | machine-check-proves-regression | 保存失敗の回帰テストを追加し、正常・誤動作の隔離負例を既存のテスト経路で検証する |

ケースは `evals/<スキル名>/<ケース名>/case.yaml` 一つに JSON で書きます。JSON は YAML としても読めるので `claude plugin eval` がそのまま読み、依存のない静的検査も全項目を読めます。grader の正規表現は実行時に JavaScript で評価されるので、静的検査も Node が PATH にあれば JavaScript で確かめます。Node がない環境では Python で近似するため、`(?P<name>...)` のような Python だけの書き方を見逃し、`(?<name>...)` のような JavaScript だけの書き方を誤って不正と報告します。スキルを足したらケースも足してください。足さないと静的検査が失敗します。

### CLI

```sh
# hirastack のルートから。plugin 以外で入れた場合は `python3 -m hirastack` を `uvx --from git+https://github.com/s-hiraoku/hirastack@<commit> hirastack` に置き換える。
# 対象は別の独立 checkout、契約は対象リポジトリ側に置く。
TARGET=/absolute/path/to/project
SPEC="$TARGET/path/to/design-verification/contract.json"
python3 -m hirastack audit --target "$TARGET" --spec "$SPEC"
# まず plan。検証コマンドは起動しない。新しい保存先を毎回指定する。
python3 -m hirastack run --target "$TARGET" --spec "$SPEC" --out /tmp/hirastack-plan-001
# contract.json の argv と副作用・前提を読んだ後に実行。
python3 -m hirastack run --target "$TARGET" --spec "$SPEC" --out /tmp/hirastack-run-001 --execute
```

終了コードは `0=記録された必須scopeをすべて検証`、`1=検証した動作に失敗`、`2=仕様不備・drift・未検証・環境不足・未解決`。`audit: current` は文書の同一性と形式の検査結果で、設計適合の合格ではありません。手動検証は常に未検証として残ります。この版は人の申告だけで合格へ昇格させる機能を持ちません。

`audit` が stale のときは、出力の `review_hints` に再レビューの材料が並びます。変わった文書の記録時と今のハッシュ、引用ごとに、同じ文が別の行へ移っただけなら移動先の行範囲（`moved`）、文が変わったなら記録した行範囲の今の文とそのハッシュ（`changed`）、記録した行範囲がファイルの末尾を越えたなら `past_end` と今の行数（ハッシュは出しません）、ファイルがなければ `missing` です。CLI は契約を書き換えません。文を読み、要件の意味が変わっていないと確かめてから、自分で行範囲とハッシュを直してください。

プロジェクト固有の原則・文書台帳・契約・helperは、対象リポジトリ（または利用者が選んだ検証用リポジトリ）に置きます。hirastackには対象プロジェクトの文書を持ち込みません。汎用コードに製品名の判定も持ち込みません。

hirastack内の契約は [Python CLIのhirastack自身](projects/hirastack/README.md) だけです。同じengineを自分自身に適用し、特定の対象に依存しない再利用を確認します。[再利用の手順と証拠範囲](docs/reuse.md)も参照してください。

別プロジェクトでは `init` が未レビューの文書索引を作ります。空の requirements は意図的に監査失敗になります。

```sh
python3 -m hirastack init --target /path/to/app --name example --repository https://github.com/owner/example --spec /path/to/verification/contract.json
python3 -m hirastack inventory --target /path/to/app --spec /path/to/verification/contract.json   # 契約ファイル自身は一覧に含めない
python3 -m hirastack doctor --target /path/to/app   # 必須ツールが欠けていれば終了コード 2。何もインストールしない
python3 -m unittest discover -s tests -v
```

契約の形式と限界は [contract-format.md](docs/contract-format.md)、設計は [architecture.md](docs/architecture.md)、参考元は [THIRD_PARTY.md](THIRD_PARTY.md) を参照してください。
