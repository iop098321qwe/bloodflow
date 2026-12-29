# Changelog

All notable changes to this project will be documented in this file. See [commit-and-tag-version](https://github.com/absolute-version/commit-and-tag-version) for commit guidelines.

## [0.0.3](https://github.com/iop098321qwe/bloodflow/compare/v0.0.2...v0.0.3) (2026-12-29)

### Features

* **cli:** request one-shot table output with --cli ([a604609](https://github.com/iop098321qwe/bloodflow/commit/a604609843135cfb16e321301115ae813b7798b2))
* **doctor:** explain Git failures and missing shortcut dependencies ([0ed0974](https://github.com/iop098321qwe/bloodflow/commit/0ed09744ee5462c04c17b91d9ab1adf411e1c80b))

### Bug Fixes

* **cli:** identify the two conflicting output flags in usage errors ([b066c93](https://github.com/iop098321qwe/bloodflow/commit/b066c939e1c511d3d21a85af253cb3ab58d54d0e))
* **scan:** keep healthy results when detached HEAD data is malformed ([2af72d3](https://github.com/iop098321qwe/bloodflow/commit/2af72d3e7a7e1975061bc17678e1ff9d85fb24b7))
* **scan:** stabilize diagnostics across overlapping scan roots ([faa338b](https://github.com/iop098321qwe/bloodflow/commit/faa338b7f32e27a9a3267ee6a735275d7266c862))

### Documentation

* **arch:** describe the installed compatibility checks ([d1c2a82](https://github.com/iop098321qwe/bloodflow/commit/d1c2a82e50ee39234f9dd8eef7c3e425e4269507))
* **cli:** migrate table scripts before the dashboard default changes ([865c4c4](https://github.com/iop098321qwe/bloodflow/commit/865c4c494000111c76366d3ebd825df2feaef725))
* **cli:** show how to select table, JSON and dashboard modes ([db6f088](https://github.com/iop098321qwe/bloodflow/commit/db6f088caf3bdffced0720fc554ed6475b581c42))
* **install:** verify table mode on old and new installations ([c4a07fd](https://github.com/iop098321qwe/bloodflow/commit/c4a07fd9fe2b3feb6317d1261e0c1678a844f87c))

## [0.0.2](https://github.com/iop098321qwe/bloodflow/compare/v0.0.1...v0.0.2) (2026-12-29)

### Features

* **cli:** diagnose Git, scan roots and optional tools with --doctor ([becf60d](https://github.com/iop098321qwe/bloodflow/commit/becf60dbe26d55aef6d0a40674a05d3b8f0c6aac))
* **cli:** display the installed BloodFlow version ([c350ece](https://github.com/iop098321qwe/bloodflow/commit/c350ecee2a76eddae7ce2790787d5cb3de2b020c))
* **tui:** copy the selected repository path with y ([33cf8f0](https://github.com/iop098321qwe/bloodflow/commit/33cf8f009f84fd0638d2c8048a1744049adb4cd7))
* **tui:** mark checkouts with live tmux sessions ([a5d5525](https://github.com/iop098321qwe/bloodflow/commit/a5d55254a1174bd36468b9fad3b3e24d93b1c10d))
* **tui:** open or focus a project terminal with t ([576c26f](https://github.com/iop098321qwe/bloodflow/commit/576c26f70097f9fdb38457121104bd306a697f42))
* **tui:** show keyboard shortcuts with the question mark key ([ff925d8](https://github.com/iop098321qwe/bloodflow/commit/ff925d83cde43f0f6e6de74bbd143d80c38cd76d))
* **tui:** show running Lazygit panes beside project sessions ([dc96e52](https://github.com/iop098321qwe/bloodflow/commit/dc96e526f424beac0de25c06555eb119afbfb4f0))
* **tui:** summarize clean, dirty, ahead and behind repositories ([a3e113b](https://github.com/iop098321qwe/bloodflow/commit/a3e113bc18c65cee91f46f032ae4210bd0ef4f2c))

### Bug Fixes

* **arch:** keep Python caches out of release archives ([46a843e](https://github.com/iop098321qwe/bloodflow/commit/46a843e3c74ac48d219c67f300461cbb99506044))
* **cli:** report missing Git once and explain launch requirements ([0f4e28a](https://github.com/iop098321qwe/bloodflow/commit/0f4e28a055df585fa1ffacbfb1e20519e1170d08))
* **scan:** explain unreadable roots and failed Git commands ([229f768](https://github.com/iop098321qwe/bloodflow/commit/229f768800dfb378885b91076d992b158994197e))
* **scan:** identify Git timeouts and keep healthy results ([ccc987e](https://github.com/iop098321qwe/bloodflow/commit/ccc987e4ef5aaf3343c2ce8b59aee2242e3dabed))
* **scan:** prevent invalid path bytes from selecting another checkout ([96776a7](https://github.com/iop098321qwe/bloodflow/commit/96776a792a678c24b3c584e9f98892616db22229))
* **tmux:** clean up detached panes after failed launches ([753e175](https://github.com/iop098321qwe/bloodflow/commit/753e17518f4f580e5b435b701f83c0c6d229ad5d))
* **tui:** keep project names readable in narrow terminals ([918d161](https://github.com/iop098321qwe/bloodflow/commit/918d16184916b949d115803b68ba6cd8543f73c6))
* **tui:** keep Unicode paths within their display columns ([33fbbc8](https://github.com/iop098321qwe/bloodflow/commit/33fbbc8b0b48b4cf4fb905d07b715933649cb5ff))
* **tui:** recover the selected checkout after a failed refresh ([aa70de4](https://github.com/iop098321qwe/bloodflow/commit/aa70de4b0426da650483bf9470c4d48cec1b3ee4))

### Documentation

* **arch:** diagnose repository, signature and package conflicts ([b33bb96](https://github.com/iop098321qwe/bloodflow/commit/b33bb9650e5337a5a4d0449f294b2b1aaa59e8e6))
* **arch:** explain signed installs and upgrades on Omarchy ([c402254](https://github.com/iop098321qwe/bloodflow/commit/c402254415213339f109775fddf984220dbc8727))
* **arch:** explain the signed upgrade test ([c898fee](https://github.com/iop098321qwe/bloodflow/commit/c898fee30bd6246c503258ea4ab6e7b936077822))
* **readme:** point Omarchy users to the signed repository ([958f650](https://github.com/iop098321qwe/bloodflow/commit/958f65039efd421d1786285b37adafd52888ea8d))
* **release:** explain automatic versioning and upgrade previews ([68363dd](https://github.com/iop098321qwe/bloodflow/commit/68363dd78e2629b8ba4526d1788e6beff841df61))
* **release:** explain how to verify and retry a deployment ([9e9490a](https://github.com/iop098321qwe/bloodflow/commit/9e9490a94ccc43bdc846be43fa4bc9f18c8cb211))
* **testing:** describe CLI and dashboard regression coverage ([580fe41](https://github.com/iop098321qwe/bloodflow/commit/580fe41e0bc6ccd8b04fd0edddd880ea314fafb9))
* **testing:** explain dashboard resource checks and results ([afde164](https://github.com/iop098321qwe/bloodflow/commit/afde16406d20598d54e52602fd770e1c74863505))
* **testing:** record scan timings and memory through 1,000 repos ([25ac967](https://github.com/iop098321qwe/bloodflow/commit/25ac967761ae0199704e7f33eba8e5d6b5dd37b4))
* **usage:** explain diagnostics, shortcuts and repository counts ([e008799](https://github.com/iop098321qwe/bloodflow/commit/e00879959c901b11b889fba8061f45169e2ecbb5))
* **usage:** explain discovery, path and dashboard limitations ([3599a79](https://github.com/iop098321qwe/bloodflow/commit/3599a7900082f378dfda1e891060beced7eab443))
* **usage:** troubleshoot missing checkouts and dashboard actions ([6602dbd](https://github.com/iop098321qwe/bloodflow/commit/6602dbd5b16585940c6cc8be1349ce17549a91e6))

## 0.0.1 (2026-12-28)

### Features

* **arch:** package BloodFlow from source and prebuilt binaries ([145b607](https://github.com/iop098321qwe/bloodflow/commit/145b6078e71733c5079c6556e665b6f5232df25e))
* **cli:** report Git worktree status in tables and JSON ([3558196](https://github.com/iop098321qwe/bloodflow/commit/3558196c67095a9519d1b47bc2d3bbd23c8778e0))
* **tui:** browse repositories and open Lazygit in tmux ([44089b3](https://github.com/iop098321qwe/bloodflow/commit/44089b3ec009f6b369f35ab63684edac61dabdc7))

### Documentation

* **readme:** explain how to build BloodFlow and navigate projects ([087e772](https://github.com/iop098321qwe/bloodflow/commit/087e77211c38e67449fa585c8b4944d65a9b1b84))
* **readme:** explain signed Arch installs and release approvals ([062914b](https://github.com/iop098321qwe/bloodflow/commit/062914b6cfb5bf8ecd0003597b1f3e56450e24d7))
* **readme:** introduce the project ([fdd089b](https://github.com/iop098321qwe/bloodflow/commit/fdd089b5289b98a002c6eb6d299794d51eb90f82))
* **testing:** show how to verify scans and benchmark worker counts ([8ff732a](https://github.com/iop098321qwe/bloodflow/commit/8ff732ad10876d8b0ca064833dadf48ea7cd73ba))
