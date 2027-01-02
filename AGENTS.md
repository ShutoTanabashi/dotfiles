# dotfiles

普段利用する設定ファイルを管理するリポジトリ

## ディレクトリ構成

各ツールごとにディレクトリを分けて設定ファイルを保存します。

## パッケージ管理

パッケージリストの構成・profile の合成規則は [`pkg/README.md`](pkg/README.md) を参照する。

| 対象 | 利用するパッケージマネージャ |
| --- | --- |
| OS 共通 | Cargo |
| macOS | Homebrew |
| Ubuntu | apt、snap |
| Arch Linux（WSL を含む） | pacman、AUR ヘルパー |
| Windows | Scoop、winget、MSYS2 |

パッケージ一覧は server / minimal を基底とし、desktop と full は差分だけを持つ。
CLI・開発ツールは server 側、GUI・デスクトップ連携ツールは desktop 側へ分類する。

## 作業時の注意点

ユーザへの応答は日本語を用いてください。

専用インストーラを利用するツールは `pkg/<os>/installers/<layer>/<tool>-install.sh`
(Windows は `.ps1`) に置く。導入方法は公式ドキュメントの推奨方法を確認し、
現行の手順が古くないか照らす。現行より良い方法があれば採用を検討する。
スクリプト冒頭のコメントには、確認した上流の版・日付・公式 URL だけをメモする
(バージョン指定はしない)。版や導入方法を見直したら、そのメモも合わせて更新する。

作業は必ずブランチを作成して行ってください。

ブランチ名は `<Issue番号>-<slug>` 形式とし、先頭に Issue 番号を付けてください。全体は ASCII 文字のみで構成してください（例: `58-chezmoi-agents-md-markers`）。
