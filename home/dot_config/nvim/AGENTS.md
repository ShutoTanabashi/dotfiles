# Neovim - AGENTS

このディレクトリはchezmoiで管理されています。

- 共有テンプレート: `home/.chezmoitemplates/nvim/`
- 展開先を直接編集せず、source stateを編集して`chezmoi apply`で反映してください。
- プラグインテンプレートにおける判定の分担は次のとおりです。
  - chezmoiテンプレートはmachine属性（`role`、`variant`など）のデータ供給のみを行い、判定ロジックを書かない。
  - 有効・無効の判定（表示環境変数など実行時に変わる条件）はLua側の`enabled` / `cond`に書き、プラグインspec内の1箇所にまとめる。
