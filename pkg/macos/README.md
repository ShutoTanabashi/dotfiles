# macOS のパッケージ導入

Homebrew で server / full の一覧を導入する。macOS 固有の desktop 差分は現在ないため、
desktop 構成も同じ一覧を使用する。

```sh
cat brew-server-minimal.txt brew-server-full.txt | xargs brew install
```

## Alacritty

Homebrew の cask は Gatekeeper チェックを理由に無効化されているため、
`brew install` では導入できない。新規導入時は公式サイトから配布されている
`.dmg` を使用する。

```sh
sh installers/desktop-minimal/alacritty-install.sh
```

## Cargo

`common/cargo-server-minimal.txt` のツールを Cargo で導入する。

```sh
cat ../common/cargo-server-minimal.txt | xargs -r cargo install
```
