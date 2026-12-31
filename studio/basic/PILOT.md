# 2026-12-31 低成本基础图卡试验

## 样本与结果

[前 10 张](../batches/basic-10/NOTES.md) 已单独归档。这批从 Mac 上缺图、带双语首句和发音分组的公开基础词中另外挑选了 100 个，未重复 10 张试做或 20 张精修词。按最早学段，初中 47、高中 27、四级 18、六级 8。按画面分四组，每组 25 张。清单与源图在 [basic-100](../batches/basic-100/manifest.json)，均待审核，未写入个人学习库或发布。

| 模板 | 可复用元素 | 复核重点 |
| --- | --- | --- |
| food | 水果、面包、盘子、食器 | sweet 容易联想到苹果或开心，slice 和 toast 要能区分 |
| nature | 树木、天空、水面、房屋、帆船 | deep 强调向下，wide 强调两岸之间，dawn 与 dusk 区分时间 |
| indoor | 家具、书、钥匙、照明 | ceiling 的箭头指天花板，防止只记住吊扇 |
| concepts | 地球、飞机、图表、测量工具 | thermometer 表示工具，temperature 表示温度变化 |

这是专门挑选的易画样本。100 个词均产出候选，不足以估计全部 6,808 个缺图词中能直接套用模板的比例。每个新词仍要选好义项和线索。建议对 sweet、shape、line、flight 等先做无字辨认，记下混淆词再决定采用、修改或暂缓。

## 资源与成本

100 张源 SVG 共 561,877 字节。最终版 Mac 本地生成用时 21.35 秒，第二次用时 21.16 秒。清单和 100 份 SVG 两次逐字节相同。这里的时间仅包括脚本渲染，不含设计、制图代码、清理和页面检查。纯本地重渲染没有模型请求。

本次从开始到预览核验的会话日志，统计窗口为 2026-12-31 12:49:02 至 12:56:36（上海时间）。计入模板制作、上批归档、返修、离线页面及验证，含本任务的并行工作。共计 130,535 个非缓存输入、10,082,176 个缓存输入、42,501 个输出 token。按 [GPT-6.3 Astra 官方标准 API 单价](https://developers.openai.com/api/docs/models/gpt-6.3-astra) 每百万分别 8、0.40、40 美元折算，约 6.78 美元，平均每张约 0.068 美元。高于试验目标 0.02 至 0.05 美元。订阅额度、实际扣款与这个折算值可能不同。没有额外调用图像生成 API。生成新词需要继续设计，不能按零成本估计。

## 复现与验收

从项目根目录运行，使用原有的项目与 Studio 虚拟环境。WORK 指向仓库外的私有工作目录，CONTENT_DATA 指向符合 [逐词复核流程](../../docs/IMAGE_RELEASE.md) 的独立数据副本。输出目录应为新目录。

```sh
studio/.venv/bin/python -B studio/basic/generate.py "$WORK/replay"
diff -r studio/batches/basic-100 "$WORK/replay"
.venv/bin/python -IB studio/basic/export.py "$WORK/bundle" --manifest "$WORK/replay/manifest.json"
make review-content CONTENT_MANIFEST="$WORK/replay/manifest.json" CONTENT_DATA="$CONTENT_DATA" CONTENT_OUT="$WORK/review"
```

generate.py 只读冻结的公开词形、首句和发音分组。可用 `--category nature` 等选项单独试画。export.py 生成离线总览、表格和含带字与无字版本的预览包。预览包不能作为发布源。正式审批使用原目录的 manifest.json 和 cards/，避免对图形二次清理。

已检查 100 词的当前首句与缺图状态、SVG 清理、字形、字层移除、压缩包完整性和图片可解码性。按 320、390、768、1024、1240 像素检查了浏览和展开，均未发生横向溢出。尚未在 iPhone 真机或正式服务器上验收，也没有学习者长期记忆效果数据。
