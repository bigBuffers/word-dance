# 2026-12-31 基础配图试做

以完整披萨、苹果计数、天色变化三种构图给 10 个缺图词制作候选。词形、发音分组和双语首句保存在 words.json。图卡在 cards/ 中，manifest.json 的十项均待审核，未写入学习库。

从项目根目录执行以下命令可以在新目录复现这批素材。

```sh
studio/.venv/bin/python -B studio/batches/basic-10/basic.py "$WORK/replay10"
diff -r studio/batches/basic-10/cards "$WORK/replay10/cards"
cmp studio/batches/basic-10/manifest.json "$WORK/replay10/manifest.json"
```

在 Mac 上首次核对时，10 张源图共 75,448 字节。模板重跑耗时 2.15 秒，未调用在线模型。2026-12-31 归档后在另一目录重跑，源图、清单逐字节相同。首版 whole 画面有分切细线，minus 右侧部分苹果重叠，归档版已修正。预览过所有带字和无字版本，尚未做真实学习评测。新批次不重复这 10 个词。
