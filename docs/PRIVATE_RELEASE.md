# Word Dance 私有站开发、发布与恢复

适用于已按私有站布局安装的 Ubuntu 24.04 单机。命令在 Mac 的仓库根目录执行。日常开发和个人学习使用不同程序与数据库。此处的生产命令只负责更新已有实例。

## 日常使用

| 操作 | 命令 | 预期结果 |
|---|---|---|
| 本地开发 | `make dev-local` | 打开 http://127.0.0.1:5173/ ，页面带「本地开发」标记。可自行注册开发账号。按 Ctrl+C 停止 |
| 查看打包效果 | `make preview-local` | 停止开发进程后打开 http://127.0.0.1:4173/ ，预览使用开发库 |
| 运行本机检查 | `make check-local` | 后端、契约、前端、冒烟和开发环境登录隔离检查。先释放开发端口 |
| 查看线上状态 | `make status-prod` | 远端主进程、HTTPS、版本摘要、数据库结构、种子、备份和回退状态 |
| 仅预演 | `make release-check` | 重新检出已提交代码，在 Ubuntu 临时副本上跑完整流程，正式服务保持运行 |
| 发布程序 | `make deploy-prod` | 自带发布预演、加密快照、切换和验收。发行文件相同会跳过重启 |
| 回退程序 | `make rollback-prod` | 验收上一版，切回程序。第一次产生实际版本变化后才有上一版可用 |
| 立即备份 | `make backup-prod` | 创建新的服务器加密快照，验证后下载到 Mac |
| 只更新本地加密副本 | `make pull-backup` | 增量拉取服务器已有备份，核验完整内容后更新 latest |

**日常发版顺序**　运行开发环境、验证功能、把要发布的改动提交到本地 main，然后执行 `make deploy-prod`。发布命令本身不执行 Git 提交和推送。仓库含未提交文件时，默认拒绝发布，避免本地调试与上线内容不符。若明确只想检查已提交的 HEAD，使用 `make release-check RELEASE_REF=HEAD`。指定其他已提交版本时，传入 main 历史内的完整提交 SHA。发布与预演均忽略指定提交之外的工作区改动。

## 公开注册和图片审核

- 站点的 `WD_REGISTRATION_MODE="open"` 允许访客通过 `/register` 注册普通账号。启动检查要求 HTTPS、安全 Cookie、回环监听、受信本机反向代理、图形验证码及已有的可用管理员。默认私有安装仍为 `closed`。
- 管理员在「管理 → 用户与邀请 → 公开注册」暂停或恢复注册。暂停状态随数据库备份保存，已有用户仍可登录。需要停止个别账号时，在用户列表点击「停用」，会撤销其登录会话并保留进度。注册不自动授予会员或私人音频权限。
- 在「管理 → 内容反馈」查看「待优化配图排行」。审核时可以忽略或标记已处理。线上关闭自动取图，替换素材仍走 [配图发布流程](IMAGE_RELEASE.md)。榜单只统计当前图片的待处理反馈。旧客户端未指定图片编号时，反馈只列入明细。
- 2026-12-31 的注册升级只接受经过审核的两个启动校验器摘要。普通程序发布保留当前注册配置。回退到只支持关闭注册的旧程序时，发布器同步恢复关闭注册。若切换中断，恢复任务根据交换和提交状态还原模式。切回旧版后，照片等旧图的反馈可能再次触发下架，应暂停收集反馈。
- 发布状态中 `tree-` 前缀代表隔离构建目录的 Git 树摘要。该标识不能作为提交号传给 `RELEASE_REF`。后续正常发版前，须核对待发布的已提交版本包含这次注册与反馈改动。

## 手机桌面和前端更新

- 手机浏览器登录并完成初始设置后，在「今日」页提供安装引导。「我的 → 桌面与更新」可随时查看步骤、版本号和更新日志。安装提示按浏览器记录，关闭后暂停 7 天，关闭 3 次后不再主动提示。已从主屏幕以独立窗口打开时隐藏安装入口。
- 发布前在 `frontend/index.html` 填写前端版本号 `wd-release` 和本次更新要点 `wd-change`，把旧版要点移入「更新日志」。前端和后端版本独立。即使未改版本号，入口脚本或样式的文件名变化也能触发更新提示。内容库或纯后端更新无需刷新前端。
- 打开应用或返回前台时，客户端联网检查站点根页面。只在「今日」页主动提示，「稍后更新」对同一构建暂停 24 小时。「立即更新」再次确认站点可用后重新加载，不清除登录信息。已停留在本功能上线前版本的用户需要先联网重新加载一次。

## 本地环境

- 开发后端默认使用 127.0.0.1 的 8011 端口，启动器拥有监听套接字。前端代理只连接本轮启动生成的私有 Unix 套接字。端口被占用、开发后端未就绪、代理目标被替换等场景均停止或拒绝请求。
- 开发库在 `.dev-data/`，首次自动导入公开种子。首个注册账号是这套本机开发库的管理员。注册、评分和词表仅保存在开发库。不要复用正式密码。Cookie 使用开发专用前缀。日常启动关闭后台调度、真实 AI、真实语音和图片生成。演示词可直接测试图卡，受保护的完整素材仅在服务器隔离副本验收。
- Mac 个人站仍可用 8000 端口。两个 launchd 任务固定到 `~/word-dance-runtime/releases/` 的独立代码、依赖与验过的前端路径。保留 `~/word-dance-data/`，日常调试只编辑工作区。个人站原先开启的后台任务可能继续生成内容，它和海外站没有自动双向同步。
- 初次建立新的 Mac 个人站固定版本时，`scripts/prepare_mac_runtime.py --commit <SHA> --frontend <已构建的前端版本目录>` 仅准备目录。使用新环境的 Python 和目录中的脚本运行 `--check <目录>`，确认两份 plist 的差异后逐个切换。回退使用对应版本的 original/ 中保存的原始 plist。重新加载同名服务前等待原进程退出。
- `scripts/smoke.py` 默认在临时目录运行。指定 `--data-dir` 要求目录尚不存在。`--port 0` 自动分配端口。`scripts/rehearse_migration.py` 从稳定数据库快照创建独立副本。对运行中的数据库先做 SQLite 一致性备份。

## 发布范围与故障处理

- Mac 检查使用仓库的 Python 3.12 虚拟环境和 Node 22.12 以上的环境。独立工作区运行 npm ci、类型检查、前端测试、后端应用回归、契约、构建和临时 HTTP 冒烟。macOS 跳过需要 GNU 工具的旧版 Linux 安装器用例。旧的 Linux 默认路径、遗漏 Polly 的测试枚举以及特定历史文档差异按精确断言报告为已知问题。标准 `make test` 仍保留原行为。
- 服务器按 SHA256 验收程序包。候选程序放入 `/opt/word-dance-releases/`，当前程序仍为 `/opt/word-dance`。相同依赖时复制服务器已安装的虚拟环境，启动前比对依赖声明、数据库迁移清单、实际 schema 和种子摘要。程序更新允许兼容现有数据的前后端代码修改。修改基础词库、迁移、启动校验器、后端依赖须单独走已审演练，不会强制覆盖或自动降级数据库。
- Ubuntu 演练使用 systemd 私有网络和只读系统挂载，在临时数据库中创建合成账号，用受限样本检查学习、媒体和双路 30 分钟音频下载、完整解码、权限隔离与撤销。运行前后对原学习内容和原账号记录做摘要比对。演练完成清理副本。
- 实际切换由独立 systemd 任务执行，防止 Mac 网络断开中止切换。记录任务名，连接中断后先查 `make status-prod`，再登录服务器用 `sudo journalctl -u <任务名> --no-pager` 查看结果。避免并发发布。备份拉取和程序切换共用锁，冲突时稍后重试。
- 最近 20 分钟有成功创建音频导出时暂缓发布。切换前确认 Caddy 临时拦截新导出，再检查一次在途请求。仅程序切换需要短暂停服。程序目录在同一文件系统原子交换，保留前一版哈希资源。验收要求进程匹配、域名 HTTPS 返回正确应用 JSON、前端首页与资源字节一致、演示词可用、学习内容和历史记录通过核验。
- 新版验收失败会尝试恢复旧程序。运行状态保存在服务器 `/var/backups/word-dance-private/program.json`。若存在 `pending.json`，开机服务先判断交换是否发生以及是否验收完成。若运维任务异常退出且仍有 pending，确认当前没有发布在运行，再停止 word-dance，运行 `sudo /usr/bin/python3 -IB /usr/local/lib/word-dance-private/server.py recover`，成功后启动 word-dance 并复核。状态不一致时先保留现场。不要删除 pending 文件来跳过校验。
- 线上账号、评分、图片和音频始终保留在 `/var/lib/word-dance/`。禁止用 Mac 库整库覆盖。例句和语音另走 [内容发布与验收](LEARNING_RELEASE.md)，配图走 [逐词复核与回退](IMAGE_RELEASE.md)。通用 `make install` 及空目录私有安装器均不用于升级这个站点。

## 备份与恢复

1. 服务器保留现有约 03:30 的数据库与图片备份。新增 `word-dance-vault.timer` 每天 04:15（Asia/Shanghai）制作加密快照。包括一致性数据库、图片、私人录音及授权、公开语音、.env、应用及依赖、运维脚本、Caddyfile 和相关 systemd 文件。数据库单独存为快照内的 `/var/backups/word-dance-private/word-dance.db`。缓存、下载中间结果、SSH 凭据和系统整盘不在备份内。
2. 加密库保留最近 8 份、14 个日点、8 个周点及 6 个月点。Mac 的 `com.word-dance.vault-pull` 按本地时钟 06:25、12:25、20:25 尝试拉取。需要用户登录、网络和原 SSH 密钥可用。镜像保存在 `~/WordDance-Backups/production/latest`，保留两代。日志在 `~/.config/word-dance/mirror.log`。Mac 长期关机时服务器继续备份，重新联网后可手动拉取。
3. 恢复密钥在 `~/.config/word-dance/recovery.key`，另有服务器 root 私有副本。务必将密钥另存于可信密码管理器或受保护的离线介质。密钥、整库、私有录音和备份不进入 Git。当前两个密钥副本分别与各自设备上的备份同机，不防整机同时丢失。
4. 在 Mac 上查看与恢复到全新私有目录可执行下面的命令。恢复时会产生包含私人资料的明文文件，请保证足够空间和访问权限。

```bash
umask 077
tools="$HOME/.config/word-dance"
repo="$HOME/WordDance-Backups/production/latest"
dest=$(mktemp -d "$HOME/WordDance-Backups/restore-XXXXXXXX")
"$tools/restic" -r "$repo" -p "$tools/recovery.key" snapshots
"$tools/restic" -r "$repo" -p "$tools/recovery.key" check --read-data
"$tools/restic" -r "$repo" -p "$tools/recovery.key" restore latest --verify --target "$dest"
```

重新搭建 Ubuntu 主机还需要重新配置 SSH、系统依赖、服务用户和权限、域名与证书、备份工具和密码。先在隔离主机复原同一快照的程序、配置、媒体和 SQLite，确认数据库完整性、图片哈希、授权、下载与账号可用。不要把恢复副本直接覆盖到仍在使用的站点。恢复后重新建立发布基线。

## 运维入口

Mac 站点配置位于 `~/.config/word-dance/production.json`，权限 0600，字段为 `target`、`domain` 和加密库 config 的 SHA256 `vault_config`。SSH 要求已核验的主机密钥和无交互 sudo 权限。配置、恢复密钥和 Mac 版 restic 准备好后，`python3.12 -IB deploy/private/install_pull.py` 安装或更新独立拉取脚本。

`deploy/private/` 中的 server.py、backup.py、probe.py 是独立运维工具。它们的受信版本由 root 安装在 `/usr/local/lib/word-dance-private/`。密钥、锁和 restic 仓库由 root 保存在 `/var/backups/word-dance-private/`，服务器 restic 可执行文件在该目录下的 bin/usr/bin/。发布入口比对本地和服务器工具摘要。运维工具升级需单独审核，普通应用发布不会替换这些文件。三个 systemd 文件和 export-guard.caddy 与此目录配套，后者插入私有站点的 reverse_proxy 之前。

## 定时恢复验收

每日加密任务允许 SQLite 在数据目录创建 WAL 辅助文件。主数据库、站点配置和媒体目录在任务内保持只读。备份完成后由同一服务运行 `verify_restore.py`，在 root 私有临时目录从最新快照还原数据库与图片，核对 SQLite 完整性、外键、管理员和每张有效配图的 SHA-256。检查结束即删除临时副本。仅当恢复验证也通过才更新 `/var/lib/word-dance-vault-status/verified`。该时间标记不包含账号或学习数据。

更新定时任务时将 `deploy/private/verify_restore.py` 与 `backup.py` 放在同一受信目录下，由 root 管理。核对 `word-dance-vault.service` 后安装到 /etc/systemd/system，执行 `systemctl daemon-reload` 和 `systemctl restart word-dance-vault.service`。用 `journalctl -u word-dance-vault.service` 查看本次恢复结果。定时器开启本身不能说明任务执行成功。此验收覆盖数据库和图片，整机恢复仍需另行演练。
