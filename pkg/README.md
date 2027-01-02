# パッケージリスト

`pkg/` は chezmoi の配備対象外であり、新しい環境をセットアップするときに参照する。
一覧は1行1パッケージで、ファイル内容をそのままパッケージマネージャへ渡せる。

## ディレクトリ

| ディレクトリ | 対象 | パッケージマネージャ |
| --- | --- | --- |
| `common/` | OS 共通 | Cargo |
| `macos/` | macOS | Homebrew |
| `ubuntu/` | Ubuntu | apt、snap |
| `arch/` | Arch Linux（WSL を含む） | pacman、AUR ヘルパー |
| `windows/` | Windows | Scoop、winget、MSYS2 |

## ツールとマネージャー

ツールごとにどの OS でどのパッケージマネージャーを使うかは
[package-sources.csv](package-sources.csv) で管理する。`tool` は OS 間で共通の
ツール名に正規化し（例: `fd-find` は `fd`、`github-cli` は `gh`）、空欄はその OS では
導入しないことを表す。値は各 OS のパッケージマネージャー名のほか、手順書で導入する
場合は `installer`、npm で導入する場合は `npm`、mise で導入する場合は `mise` とする。

`mise` で管理する Node.js、Marp CLI、Neovim の Node provider は
`~/.config/mise/config.toml` で宣言する。mise 本体を導入した後に
`mise install` を実行する。

一覧を変更したら、CSV との整合性を検証する。

```sh
python3 pkg/check_package_sources.py
```

## 専用インストーラ

パッケージリストに含まれないツールは、`pkg/<os>/installers/<layer>/` に
スクリプトとして用意し、CSV では `installer` と表す。`<layer>` は
プロファイル合成の層名であり、実行手順は各 OS の README を参照する。

## プロファイルの合成

ファイル名は `<manager>-<role>-<variant>.txt` とする。存在するファイルだけを、次の
順序で連結して導入する。

| 構成 | 連結する層 |
| --- | --- |
| server / minimal | `server-minimal` |
| server / full | `server-minimal` → `server-full` |
| desktop / minimal | `server-minimal` → `desktop-minimal` |
| desktop / full | `server-minimal` → `server-full` → `desktop-minimal` → `desktop-full` |

`server-minimal` は CLI・開発ツールの基底である。`desktop-minimal` は GUI・入力・
表示・デスクトップ連携の差分、`*-full` は対応する chezmoi full 構成の追加分だけを
持つ。したがって desktop は server の、full は minimal のスーパーセットになる。

各 OS・共通領域の導入コマンドと手動手順は、配下の README を参照する。
