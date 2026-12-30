# 学习内容迁移与验收

以下流程适用于两端使用相同基础词库和数据库版本 23 的站点。所有脚本使用项目的 Python 3.12 虚拟环境，从项目根目录执行。运维命令中的变量由操作者填写，私有目录放在仓库和 Web 静态目录之外。不要把数据库、清单、私人素材、用户数据或环境配置提交到 Git。

## 准备恢复点

1. 在源站和目标站各执行一次带图片的数据库备份，在独立目录恢复并检查。使用 SQLite 在线备份接口或已恢复的独立数据库，不要直接复制仍有 WAL 写入的数据库文件。
2. 单独保留录音、完整性标记、个人授权指针、旧程序和受保护的环境配置。核对缓存文件，自动淘汰可能导致仅靠后续缓存无法复原。对新备份计算摘要并在另一台设备上确认可读。
3. 以目标站最新备份建立演练副本。确认已选择正确的账号与词库。单独导入经授权的个人进度和当前有效图片，保持图片署名与许可。下列脚本只处理公开基础词的学习内容及已授权的私人录音。它们不会迁移账号、密码、管理权限或图片。

## 在源站制备

`SOURCE_DB` 为独立数据库快照，`SOURCE` 包含 images 和 audio。个人基础包目录 `BASE` 包含按摘要分目录的 M4A 文件，公开包 `POLLY` 下有 neural 目录。使用已经解包并校验的发布目录 `RELEASE`。

```sh
umask 077
mkdir -m 700 "$OUT"
python scripts/migrate_learning_content.py export --db "$SOURCE_DB" --bundle "$OUT/content.json.gz"
python scripts/pack_learning_audio.py --db "$SOURCE_DB" --cache "$SOURCE/audio" --base "$BASE" --output "$OUT"
python scripts/verify_learning_release.py --record "$OUT/reference.json" --db "$SOURCE_DB" \
  --data-dir "$SOURCE" --app "$RELEASE" --username "$LEARNER" --personal-root "$BASE" --polly-root "$POLLY"
```

打包时只选公开词条对应的录音。可通过 `--serena` 指定独立的补充英音词头目录。打包需要 FFmpeg。缺失的其他中文例句译文不妨碍听力选中句播放。若要导入所有英文例句，请先核对报告中的缺口。使用受保护的通道传输归档和参考清单，并独立核对整包 SHA-256。

## 在目标副本核验

先关闭副本内的定时任务和 AI 生成。以下命令的 `DATA` 指向副本。保留结果摘要，目标词条使用词头匹配。遇到内容冲突时整笔导入回滚，检查差异后再继续。

```sh
set -eu
for action in check import verify
do
  python scripts/migrate_learning_content.py "$action" --db "$DATA/word-dance.db" \
    --bundle "$OUT/content.json.gz" --sha256 "$CONTENT_SHA"
done
```

将已导入的数据库通过 SQLite 备份接口保存为独立、已合并 WAL 的 `SNAPSHOT`。仅选择在该站点有私人完整基础录音授权的有效账号。安装器会重新推导允许的文件名，保留原始版本和管理标记。使用 `--check` 先做只读预检，去掉该选项执行安装，最后使用 `--verify` 只读验收。只装主包时省略两个 extra 参数。

```sh
python scripts/install_learning_audio.py --data-dir "$DATA" --db "$SNAPSHOT" --username "$LEARNER" \
  --main "$OUT/learning-main.zip" --main-sha256 "$MAIN_SHA" \
  --extra "$OUT/learning-extra.zip" --extra-sha256 "$EXTRA_SHA" --check
```

完成安装后运行下列发布检查。命令返回非零时先排查差异。参考清单包含发布产物摘要，应用更新时应从经审查的新产物生成对应清单。

```sh
python scripts/verify_learning_release.py --compare "$OUT/reference.json" --data-dir "$DATA" \
  --app "$RELEASE" --username "$LEARNER" --all-english --smoke
```

检查覆盖应用清单、基础词典、排序、词形、学习卡、舞步、有效图片及对应文件、用户原有学习词条与日志、两套基础录音和学习录音。允许目标新增学习记录。`--all-english` 要求两种口音的词头和可朗读英文例句。`--smoke` 需要当天有包含例句的听力列表，验证登录页示例及两种 30 分钟导出，使用 FFmpeg 解码成品。

## 正式切换

在切换前保留目标站的新快照。确认账号、词条、录音授权及内容与演练时一致，暂停写操作与后台任务，按上述步骤在当前数据库导入并复核。不要用演练库覆盖线上数据库。重新启动后验证公开演示、真实登录、学习卡、词详情、磨耳朵、下载和跨账号隔离。公开版离线只使用基础录音，私人录音保持按账号隔离。

如需回退，先保存切换后的新增记录。恢复与旧库匹配的程序、图片和录音版本，核对新增记录、账号授权及播放列表后再恢复流量。站点恢复后再次备份并检查图片归档。
