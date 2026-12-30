# word-Dance 私人站部署步骤

2026-12-30 · 单台 Ubuntu 24.04 · 个人试用 · 适用于全新主机

**先用测试域名和基础词库。** Mac 在切换前继续提供服务。发布包内没有个人账号、会话、语音、图片和学习历史。用临时站登录并验证 20 个示例词后，再决定第一批实际迁移哪些数据。

## 1. 在 Mac 准备材料

已生成的 `word-dance-private.tar.gz` 是从工作区打包的程序、前端、许可和基础词库。旁边的 `.sha256` 文件校验归档，`demo.jsonl` 是待审阅的 20 词试音文本。无需将个人词表、数据库或云凭证放入程序包。

若修改了代码，可在仓库根目录执行下列命令重新生成到**新目录**。有可用发布包时跳过。

```bash
cd ~/word-dance
OUT="$(mktemp -d "$HOME/Downloads/word-dance-XXXXXXXX")"
(cd frontend && npm ci)
.venv/bin/python scripts/build_private_release.py --output "$OUT/word-dance-private.tar.gz"
.venv/bin/python scripts/polly_manifest.py --source demo --output "$OUT/demo.jsonl"
```

该打包方式使用已安装的本地 Python 3.12 环境、Node ≥ 22.12 和 Git。会重新运行前端类型检查并构建到临时目录，保留家中服务的前端。当前工作区有未提交的下载功能，直接克隆仓库会遗漏。

## 2. 离线估价和试音

在仓库根目录执行，`OUT` 取已生成的文件夹。`demo` 仅读取基础词库，不接触个人数据库。以下命令只在本地运行。

```bash
cd ~/word-dance
OUT="$HOME/Downloads/word-dance-private-20261229"
AUDIO="$HOME/word-dance-polly-trial"
mkdir -p -m 700 "$AUDIO"
.venv/bin/python scripts/prepare_polly.py --input "$OUT/demo.jsonl" --output "$AUDIO/polly" --dry-run
cat "$OUT/demo.jsonl"
```

本次 40 段共 294 字符，按[神经语音公开单价](https://aws.amazon.com/polly/pricing/)约 0.0047 美元，按实际账单结算。首次试音建议美音 Joanna 和普通话 Zhiyu。另支持 Emma 英音。见 [Polly 音色表](https://docs.aws.amazon.com/polly/latest/dg/available-voices.html)。

**下列步骤会访问外部服务。** 确认可以合成清单里的文本，并接受费用后才执行。Mac 上需有可用的 `ffmpeg` 和仅授权 `polly:SynthesizeSpeech` 的 AWS 凭证。建议在本机用独立 AWS 配置及临时凭证，不把密钥交给网站。若尚未配置 AWS，可以先完成第 3 至 5 步的基础试装。

```bash
# 有 ffmpeg 时跳过安装
command -v ffmpeg || brew install ffmpeg
python3.12 -m venv "$AUDIO/venv"
"$AUDIO/venv/bin/python" -m pip install -e backend boto3
"$AUDIO/venv/bin/python" scripts/prepare_polly.py --input "$OUT/demo.jsonl" \
  --output "$AUDIO/polly" --max-chars 500 --synthesize --confirm-upload
"$AUDIO/venv/bin/python" scripts/prepare_polly.py --input "$OUT/demo.jsonl" \
  --output "$AUDIO/polly" --verify
```

默认区域为新加坡 `ap-southeast-1`，引擎为 `neural`。脚本在批次超出上限时拒绝整批发送，按语言和文本去重，已有文件跳过。中断后先重新估价。单次上限不会跨次累积，超时请求可能已经计费。合成后同时做解码检查和人工试听，核对音色、重音、停顿及中文释义。建议备份通过验收的录音。

原站的个人在学词表要另行审核。`scripts/polly_manifest.py --source learning --limit 20 --output "$AUDIO/review.jsonl"` 会用本机同名学习账号的可听范围，包含例句，需以 `.venv/bin/python` 执行。可用 `--start` 分段或 `--both-accents` 增加第二套英文。文件只含语言和朗读文本，文本本身仍可能有隐私。不要把整个个人数据库发给语音服务。

## 3. 主机、网络与传输

1. [腾讯云轻量应用服务器](https://buy.cloud.tencent.com/lighthouse)选新加坡、Linux 入门型、Ubuntu 24.04 LTS、2 核 4 GB、60 GB、峰值 30 Mbps、公网 IPv4、一个月。[价格以结算页为准](https://cloud.tencent.com/document/product/1207/73452)。启用 SSH 密钥和账号多因素认证。暂时把 SSH 和测试站访问限制在自己的来源地址。
2. 先测普通线路。若要测试[优选流量](https://cloud.tencent.com/document/product/1207/104336)，新加坡启用前需换 IP。选定线路后再设置测试子域名 A 记录。不要让错误的 AAAA 记录指向其他服务器。
3. 先用 SSH 登入并核验主机身份。下文 `wd-sg` 是你在 Mac 上配置的主机别名，绑定有 sudo 权限的普通登录用户。`trial.example.com` 要替换成自己的域名。请勿在聊天中发送密码、密钥或验证码。

在 Mac 上只上传程序包和校验值。

```bash
cd "$OUT"
shasum -a 256 -c word-dance-private.tar.gz.sha256
scp word-dance-private.tar.gz word-dance-private.tar.gz.sha256 wd-sg:
ssh wd-sg
```

## 4. 在新 Ubuntu 上安装

以下命令适用于空白主机。已有同名服务、账号或目录时先停下检查，避免覆盖。安装 Caddy 时先保持云防火墙限制。只允许代理对外服务，应用的 8000 端口始终不开放公网。

```bash
cd "$HOME"
sha256sum -c word-dance-private.tar.gz.sha256
sudo apt-get update
sudo apt-get install -y python3.12-venv ffmpeg caddy curl
sudo useradd --system --user-group --create-home --home-dir /var/lib/word-dance-user --shell /usr/sbin/nologin word-dance
sudo install -d -m 700 -o word-dance -g word-dance /opt/word-dance /var/lib/word-dance
sudo -u word-dance -H tar -xzf - --strip-components=1 -C /opt/word-dance < word-dance-private.tar.gz
sudo -u word-dance -H sh -c 'cd /opt/word-dance && sha256sum -c SHA256SUMS'
```

上下两次校验都应全部通过。把下方的域名和管理员名改为实际值。进入最终发布路径后先预检，正式运行时在终端输入两次新密码。安装器会生成独立密钥、安装依赖、迁移空库、导入基础词、创建管理员并检查权限。它只接受全新空数据目录，无法直接用作升级脚本。

```bash
DOMAIN=trial.example.com
ADMIN=owner
sudo -u word-dance -H python3 /opt/word-dance/deploy/install-private.py \
  --data-dir /var/lib/word-dance --domain "$DOMAIN" --admin "$ADMIN" --dry-run
sudo -u word-dance -H python3 /opt/word-dance/deploy/install-private.py \
  --data-dir /var/lib/word-dance --domain "$DOMAIN" --admin "$ADMIN"
```

## 5. 先在回环地址验证，再启用 HTTPS

安装器会在 `/var/lib/word-dance/deploy` 输出文件。由管理员检查实际路径、服务用户、启动命令、域名和备份参数。确认后台任务、AI、外部取图、公开注册均关闭。请勿把服务用户可写目录直接作为 systemd 的长期配置来源。

```bash
D=/var/lib/word-dance/deploy
sudo cat "$D/word-dance.service" "$D/word-dance-backup.service" "$D/word-dance-backup.timer" "$D/word-dance.caddy"
sudo systemd-analyze verify "$D/word-dance.service" "$D/word-dance-backup.service" "$D/word-dance-backup.timer"
sudo install -m 644 "$D/word-dance.service" "$D/word-dance-backup.service" "$D/word-dance-backup.timer" /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now word-dance.service word-dance-backup.timer
curl -fsS http://127.0.0.1:8000/api/health
sudo systemctl start word-dance-backup.service
sudo ls -lh /var/lib/word-dance/backups
```

检查 `status=ok`、`registration_mode=closed`、`needs_setup=false`，并确认数据库与图片备份同时生成。若失败，用 `sudo journalctl -u word-dance.service -n 80 --no-pager` 排查。确认管理员登录及基础词库后再放宽测试访问。

```bash
sudo install -m 644 "$D/word-dance.caddy" /etc/caddy/word-dance.caddy
sudo cp -a /etc/caddy/Caddyfile "/etc/caddy/Caddyfile.before-wd-$(date +%s)"
sudoedit /etc/caddy/Caddyfile
```

在主配置**站点块外**加一行 `import /etc/caddy/word-dance.caddy`，保留现有站点。确认域名解析后开放 80 和 443 供证书验证，SSH 继续限制来源。在尚未确认域名和 HTTPS 前，可先停在回环验证阶段。参看 [Caddy 导入说明](https://caddyserver.com/docs/caddyfile/directives/import)与[自动 HTTPS 条件](https://caddyserver.com/docs/automatic-https)。

```bash
sudo caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile && sudo systemctl reload caddy
curl -fsS "https://$DOMAIN/api/health"
```

## 6. 上线前跑通 iPhone 的 30 分钟流程

1. 试音入口需要包含 `/api/listen/export/sample` 的程序版本，2026-12-29 的原始包没有此入口。首次试用 20 词时，在 Mac 已校验的录音目录中创建 `sample.txt`，每行是一个基础词库词头，顺序决定播放顺序。再把这个目录传到登录用户的**新目录**。不要传 AWS 配置、整份个人词表或原站的系统语音缓存。

```bash
python3 - "$OUT/demo.jsonl" "$AUDIO/polly/sample.txt" <<'PY'
import json, sys
from pathlib import Path
rows = [json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines() if line.strip()]
words = [row["text"] for row in rows if row["lang"] == "en-US"]
assert len(rows) == 40 and len(words) == len(set(words)) == 20
with open(sys.argv[2], "x", encoding="utf-8") as marker:
    marker.write("\n".join(words) + "\n")
PY
scp -r "$AUDIO/polly" wd-sg:polly-trial
```

2. 在 Ubuntu 上首次安装录音。确认 `/var/lib/word-dance/polly` 还不存在，然后执行下列命令。后续增量同步需另行核对清单和校验值。

```bash
sudo cp -R "$HOME/polly-trial" /var/lib/word-dance/polly
sudo chown -R word-dance:word-dance /var/lib/word-dance/polly
sudo chmod -R u=rwX,go= /var/lib/word-dance/polly
sudo -u word-dance -H sed -i 's/^WD_AUDIO_PROVIDER="off"$/WD_AUDIO_PROVIDER="polly"/' /var/lib/word-dance/.env
sudo -u word-dance -H env WD_DATA_DIR=/var/lib/word-dance /opt/word-dance/.venv/bin/wd audio-voices
sudo -u word-dance -H env WD_DATA_DIR=/var/lib/word-dance /opt/word-dance/.venv/bin/wd check providers
sudo systemctl restart word-dance.service
```

3. 确认美音和普通话各有 20 段。登录已完成引导的管理员账号，打开 `/listen?source=sample`。试音单独使用美音和词典释义，不改账号口音、个人词表或学习进度。任一录音缺失时不显示该入口。试音期间，其他词表仍由设备朗读。要停用试音且未备齐其他录音，先将 `WD_AUDIO_PROVIDER` 改回 `off` 并重启服务。保留 `polly/sample.txt`，完整录音包通过校验后由 `polly/neural/library.sha256` 启用完整词库。

   apple book tree water flower window morning music friend school garden rain river sky cloud mountain road walk run smile

4. 在 iPhone 上用 Safari 打开测试域名，走「磨耳朵 → 试音 → 跟着听 → 下载离线音频 → 30 分钟」。打开中文与循环，生成后十分钟内点「保存到手机」。保存到「文件」的本机目录。关闭 Wi-Fi 并开启飞行模式，锁屏听完，测试耳机暂停、恢复和来电打断。再用蜂窝网络重复一次，家中 Mac 应可关机。
5. 连续三晚记录生成耗时和下载耗时。建议缓存齐备时总耗时低于 60 秒，下载成功 10/10 次。15、45、60 分钟也各测一次。测试通过后再决定续费。

### 6.1 完整词库录音

基础词库独立于个人词表，当前共 9,618 词。按播放器的美音与释义文本去重后共 19,073 段。录音清单可用 `scripts/polly_manifest.py --source library --output <新文件>` 在本机核对。它不读取个人数据库。词库变更后要重新检查清单及费用。

个人录音包的根目录应有 `library.jsonl`，录音及试音词表位于 `audio/`。安装前逐段解码并核对传输校验和。以站点服务用户在正确的 `WD_DATA_DIR` 下执行 `python -m wd.personal_audio install --user <账号> --source <私有目录>` 会核对整套录音并切换该账号的版本。旧版本目录保留。管理授权仅适用于 20 词试音，若需恢复管理权限，单独执行 `enable-manager --user <账号>`。不向公开目录复制个人录音。

公开版使用 20 词试音的 40 段原始 MP3 和同一批词库的 19,033 段 Polly 增量。当前 CloudShell 制备程序只接受锁定的增量清单。先用 `python3 worddance-run.zip` 离线估价，核对费用与区域后才执行合成。在 Mac 取回原始 ZIP 后，从项目目录离线导入。

```bash
.venv/bin/python -B scripts/import_polly_library.py \
  --zip "$HOME/Downloads/worddance-polly-full.zip" \
  --demo "$AUDIO/polly" --output "$AUDIO/verified-library"
```

`--demo` 要包含原始 `sample.txt` 和 `neural/`。输出目录必须尚未创建，FFmpeg 不在 PATH 时可传 `--ffmpeg` 指定完整路径。导入程序核对集合、检查归档路径、验证每段 MP3 并逐段解码，全部通过后才生成可部署的 `polly/`。该操作仅在本机准备文件。部署时先保留原始目录，再整体切换，避免混用新旧录音。启用完整 Polly 包会影响所有未单独分配音源的账号。发布与开放注册是两个独立操作。

完整账号可打开 `/listen?source=library`，检查首尾词、从指定序号导出与账号隔离。词库可用性由安装时写入的录音清单指纹决定。若指纹与当前版本不符，请重新核验录音，勿手工填写指纹或删除试音标记。

## 7. 正式迁移与回退

带有学习卡、配图和预生成语音的站点应执行[学习内容迁移与验收](LEARNING_RELEASE.md)。在独立副本上核对文件、词条和录音后再切换。基础词库导入不覆盖这一步。

- 首次安装只带基础词库。示例账号、试音、不完整的测试站都不作为正式数据来源。现有 Mac 数据库不止一个账号，先确认允许迁移的账号、关联数据和内容范围。只迁个人时需另行完成数据筛选和核对，禁止直接上传整库。仅导入基础词库无法保留例句、学习进度、图片和会员记录。
- 正式切换前同步离线评分，记录旧站本地书签，暂停旧站写入和调度，生成含图片的一致快照并在独立目录演练恢复。核对管理员、权益、学习历史、活动内容、任务及会话，再在新站恢复必要的定时任务。没有验证新站每日批次前保留原站。私人服务的 systemd 单元限制主动联网，启用外部服务要单独复核。
- 已有真实新写入时，先保护新库并核对增量，再回滚兼容代码。测试期间可随时停止 `word-dance.service` 并移除新增的 Caddy 导入行，验证配置后重载。原 Mac 继续可用。每日备份仍需加密复制到异地，并单独备份录音和密钥。

## 8. 本次验证范围

2026-12-29 在 Mac 上解包并逐项校验 272 个文件，用独立 Python 3.12 虚拟环境安装。基础库版本 23，含 9,618 词和 1 个新管理员。已验证管理员登录、关闭注册、含图片归档的备份、Caddy 本地证书反向代理、拒绝未登录访问音频。试音清单 40 段均与全新种子库匹配。模拟合成测试覆盖去重、预算限制、重复执行、损坏文件、权限变更和跨账号下载隔离。

| 请求时长 | 模拟录音导出结果 | 文件大小（十进制） |
| --- | --- | --- |
| 15 分钟 | 15 分 05 秒 | 5.73 MB |
| 30 分钟 | 30 分 04 秒 | 11.40 MB |
| 45 分钟 | 45 分 02 秒 | 17.07 MB |
| 60 分钟 | 60 分 00 秒 | 22.75 MB |

各档 M4A 均已完整解码。合成到目标时长后会读完当前词。前端类型检查和 138 项相关测试通过，部署配置相关 5 项测试通过。后端选测 452 项，450 项通过。两处配置测试待更新，一处固定旧语音来源列表，另一处在 Mac 上比较 Linux 路径与解析后的路径，原版本也有该差异。未改动测试文件。

仍需在实际 Ubuntu 主机上验证 systemd、正式证书、网络、真实语音质量、iPhone 锁屏播放和异地恢复。测试用的临时管理员、证书与模拟录音均不随包发布。
