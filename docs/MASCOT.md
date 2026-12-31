# Word Dance 吉祥物「跳跳」

2026-12-31 确定沿用登录页的白兔作为品牌吉祥物。「跳跳」是暂用名，可在 `frontend/src/i18n/zh.ts` 的 `app.mascot` 调整。

## 形象与动作

跳跳有一对粉色内耳、奶白色毛发、深褐色眼睛和橙色围巾。围巾中央绣着白色的 W。桌面头像沿用蓝色底，缩短了耳朵和围巾末端，让头像在小尺寸下更清楚。

| 造型 | 使用位置 | 动作 |
| --- | --- | --- |
| wave | 今日目标完成 | 扬起爪子，短暂挥手 |
| up | 登录页 | 乘热气球升空，字母同步上升 |
| jump | 登录页 | 蹬地、越过小溪、落地回弹 |
| cold | 登录页 | 抱紧围巾，和字母一起发抖 |
| cheer | 本次学习结算 | 眯起眼睛，举起双爪跳一次 |

配图首先要让人看出词义。角色适合演示动作和情绪，具体物品和需要观察细节的词可直接画主体。保持学习卡和测验题目清晰，避免吉祥物提前透露答案。登录演示默认静音，开始输入时暂停。用户开启减少动态效果后显示静态姿势。

## 在项目中复用

- `frontend/src/components/brand/Rabbit.tsx` 是小兔造型的公共源文件。它输出 SVG 分组，使用时放入 SVG。多个实例可同时显示。
- `BalloonRide.tsx` 组合热气球和小兔。`Mascot.tsx` 负责应用内挥手和庆祝，搭配标题使用。`BrandName.tsx` 显示头像及现有站点名称。
- `BrandIcon.tsx` 负责网页、iPhone 主屏幕和 Android 可裁切图标。Android 的主体放在以画布中心为圆心、半径为边长 40% 的安全区，iPhone 图标使用不透明底。原生应用与小程序另有资源目录。
- 登录示例使用独立场景与短句，通过 `/api/demo` 提供的公开单词和动作选择场景。其他服务端图卡沿用原有展示组件。学习词库、例句和媒体文件保持独立。

## 重新导出

在 Mac 上从项目根目录执行，使用前端已有的依赖和 macOS 自带的 sips。

更新网页和主屏幕图标时运行以下命令。

```sh
node frontend/scripts/brand-icons.mjs
```

导出脚本按图标内容生成统一版本号，更新 `frontend/index.html` 和 `frontend/public/manifest.webmanifest` 中的图标地址。站内头像和安装引导复用页面中的地址。应用 ID、清单地址和原图标文件路径保持不变。若直接替换了图标文件，运行 `node frontend/scripts/brand-icons.mjs --sync-urls` 即可同步版本号，无需重新生成图片。

发布后在手机上检查「添加到主屏幕」的图标预览。已安装的网页应用可能保留旧图标。若需重新添加，先确认新入口能打开、账号可登录，再移除旧入口。

打包素材时指定一个新目录。此命令导出五组透明 SVG、1024 × 1024 PNG、图标和可离线打开的 `index.html` 预览页，不写入网页的 public 目录。

```sh
node frontend/scripts/brand-icons.mjs --kit "$HOME/Downloads/WordDance-Mascot-$(date +%Y%m%d-%H%M%S)"
```

插画导出为静态姿势，动作时序保留在前端组件的 CSS 中。
