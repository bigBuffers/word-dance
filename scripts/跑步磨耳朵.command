#!/bin/bash
# Double-click in Finder on the Mac that hosts word-dance.
set -e
cd "$(dirname "$0")/.."
if [ ! -x .venv/bin/python ]; then
    echo "找不到项目的 Python 环境，请在 word-dance 的 scripts 目录运行这个文件。"
    exit 1
fi

echo "跑步磨耳朵 · 在本机导出一条 M4A"
echo "按回车接受括号里的默认选项。"
echo "1  学习中       2  今日       3  已认识"
read -r -p "选择词表 [1]  " choice
case "$choice" in
    ""|1) source=learning ;;
    2) source=today ;;
    3) source=known ;;
    *) echo "请输入 1、2 或 3。"; exit 1 ;;
esac
read -r -p "从第几个词开始 [1]  " start
if [ "$source" = today ]; then
    default_duration="听到最后"
else
    default_duration="30"
fi
read -r -p "听多少分钟 [$default_duration]  " minutes
args=(--source "$source" --start "${start:-1}")
if [ -n "$minutes" ]; then
    args+=(--minutes "$minutes")
fi
.venv/bin/python -IB scripts/export_listen.py "${args[@]}"
echo "请将下载目录里的 M4A 传到自己的手机，在本地播放器中打开。"
if [ -t 0 ]; then
    open "$HOME/Downloads"
fi
