# Ubuntu のパッケージ導入

パッケージリストに含められない手順、または追加の設定が必要なツールの導入手順を記載する。

## apt と snap

desktop / full の例。各 profile の合成規則は [../README.md](../README.md) を参照する。

```sh
cat apt-server-minimal.txt apt-server-full.txt \
  apt-desktop-minimal.txt | xargs -r sudo apt install -y
cat snap-desktop-minimal.txt | xargs -r sudo snap install
cat snap-classic-server-minimal.txt | xargs -r sudo snap install --classic
```

## Cargo

`common/cargo-server-minimal.txt` と `cargo-server-minimal.txt` のツールを Cargo で
導入する。

```sh
cat ../common/cargo-server-minimal.txt cargo-server-minimal.txt | \
  xargs -r cargo install
```

## APM

APM (Agent Package Manager) は公式インストーラーを使用して導入する。

```sh
sh installers/server-minimal/apm-install.sh
```

APM の管理方針は
[../../docs/apm.md](../../docs/apm.md) を参照する。

## Herdr

Herdr は公式インストーラーを使用して導入する。

```sh
sh installers/server-minimal/herdr-install.sh
```

## Gibo

Ubuntu のパッケージには `gibo` がないため、Go で導入する。

```sh
sh installers/server-minimal/gibo-install.sh
```

## WezTerm

WezTerm は公式の APT リポジトリを使用して nightly バージョンを導入する。

```sh
sh installers/desktop-minimal/wezterm-install.sh
```
