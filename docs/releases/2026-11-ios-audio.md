# 发布说明 · 2026-11 · iPhone / iPad 先播服务器音频（前端，无迁移）

基线 `main @ 069ba49`。上线时（2026-11-29）改动没有提交，是从线上检出的工作区直接发布的；2026-11-30 提交为 `5b9d220`（转正记录见 `2026-11-bank-listen.md` 第 6 节）。只改前端和文档，后端不变；没有迁移、不动 `.env`。
状态：**已上线**（2026-11-29 11:58，这台 Mac，前端快照 `frontend-releases/069ba49-ios-audio`，服务重启约 1 秒）。当天 12:11 的自由复习快照（`2026-11-bank-study.md`）里包含这份改动。2026-11-30 13:33 起线上是按提交号命名的快照 `frontend-releases/0a2be29`，内容不变。
起因：2026-11-29 sqin：「为啥 iphone 手机 网页打开 没有声音」，看过原因后回复「改下，单独上线」。

---

## 1 原因和改法

sqin 的 iPhone（iOS 18.7，Safari）上，学习卡是用手机自带的英文语音（Web Speech API）朗读的——当天他在手机上学习时，服务器没有收到一条音频请求。按用户报告，iOS 在静音模式下不出这种朗读的声音，而网页里的音频、视频照常有声；这一条是推断，没有官方说明，也没有在那台手机上证实。

改法：iPhone / iPad 上的浏览器（`iosBrowser()`：UA 含 iPhone / iPad / iPod，或自称 Mac 但有多个触点的 iPadOS 桌面模式），只要服务器有音频，`speechRoute()` 就先走服务器片段。电脑、安卓手机、App 壳不变；磨耳朵本来就在所有设备上先播服务器片段。另外，退出登录、会话过期、未登录时把音频开关关掉，否则 iPhone 在登录页示例卡上会没有声音直到刷新。

## 2 验收

- 前端 735 个测试全部通过（新增 5 个，做过改坏变红的检查），类型检查、文案检查、文档契约测试、契约审计通过。
- 无界面浏览器分别冒充 iPhone、iPad（桌面模式）、Mac、安卓手机点发音：前两者请求了服务器音频（206，`audio/mp4`），后两者没有。
- 两名独立审查者，结论是可以上线；其中一名在 macOS 的 WKWebView 里按服务器的真实响应头播放了片段，范围请求、带登录 cookie、同一个播放器连续换地址播放都正常。
- 全部 46604 条英文文本都有缓存片段；服务器文本规则拒绝的只有 6 条（含算式的例句）。
- **没有覆盖到的**：真的 iPhone。上线 4 分钟后服务器日志里出现了这个账号的音频请求（12:02:41，206），说明手机已经在走新路线；有没有声音要 sqin 在手机上确认。

## 3 回滚

前端指回 `frontend-releases/0a86fb4` 并重启（这会连同自由复习和磨耳朵的词库来源一起退掉；只退发音而保留它们需要重新构建）：

```sh
D=/Users/sqin/word-dance-data; PREV=frontend-releases/0a86fb4
test -f $D/$PREV/index.html && ln -sfn $PREV $D/frontend.tmp && python3 -c "import os; os.rename('$D/frontend.tmp','$D/frontend')" && launchctl kickstart -k gui/$(id -u)/com.word-dance.server && sleep 5 && curl -s --noproxy '*' http://127.0.0.1:8000/api/health || echo 'ROLLBACK NOT COMPLETED: fix the error above, then rerun this line'
```

连代码一起退（2026-11-30 提交之后）：三项按相反顺序撤销是干净的——`git revert 0a2be29 eefe185 5b9d220`，然后重新构建前端快照并重启。只撤这一项而保留另外两项，`git revert 5b9d220` 会在 `docs/API.md` 和 `frontend/src/auth/AuthContext.test.tsx` 上冲突，要手工解决。两种都只在临时工作树里试过。

## 4 要知道的

1. 每次打开页面后的第一张卡不会自动读：iOS 要求先有一次点击。点过一次 🔊 或打过一次分之后，后面的卡会自动读。
2. 静音模式下也会出声，并且会打断手机上正在放的音乐或播客。想安静时关掉设置里的「自动发音」或调低媒体音量。
3. 那 6 条含算式的例句在 iPhone 上点 🔊 会提示「这段文字无法发音」。
4. 搬到 Linux 只读音频镜像之前要处理：缺片段时退回手机语音的那一步发生在点击之外，iOS 会直接丢弃，预计没有声音也没有提示（Mac 上的 `say` 不会缺片段，现在碰不到）。
5. 将来的 iOS App 壳用的系统朗读同样受静音开关影响，发布前要改成媒体播放类别或也先播服务器片段。
