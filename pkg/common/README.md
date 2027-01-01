# OS 共通のパッケージ導入

Cargo 管理に留めるツールの一覧。配布のあるツールは各 OS の
[../package-manager-matrix.csv](../package-manager-matrix.csv) に従う。

Cargo で server / minimal の一覧を導入する。OS 固有の差分は現在ないため、
desktop / full 構成も同じ一覧を使用する。

```sh
cat cargo-server-minimal.txt | xargs -r cargo install
```
