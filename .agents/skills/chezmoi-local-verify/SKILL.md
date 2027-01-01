---
name: chezmoi-local-verify
description: この dotfiles リポジトリの source state を、マシンの既定 chezmoi source に触れずに検証・適用するためのスキル。既定 source とリポジトリの内容が異なる環境で、リポジトリ側の設定を一時的に確認・反映したいときに使う。
---

# chezmoi ローカル検証

マシンの既定 source とリポジトリの source state が異なる場合があるため、
`-S` でリポジトリ側の source を明示して作業する。

-   リポジトリ側 source を使う: `chezmoi -S <source> ...`
-   差分を確認する: `chezmoi -S <source> diff`
-   対象ファイルだけ dry-run する: `chezmoi -S <source> apply --dry-run <target>`
-   対象ファイルだけ適用する: `chezmoi -S <source> apply <target>`

避ける作業:

-   既定 source に対して `chezmoi apply` しない。
-   `-S <source>` を付けても、対象を指定しない `chezmoi apply` はしない。
-   既定 source を直接編集しない。
-   環境変数で source を切り替えず、毎回 `-S` を明示する。
