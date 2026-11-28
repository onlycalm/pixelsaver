#!/bin/sh
# 运行纯 Python 测试与 Vim headless 集成测试。
set -eu

cd "$(dirname "$0")/.."

echo "== python tests =="
python3 -m unittest discover -s tests -p 'test_*.py' -v

echo "== vim integration test =="
rm -f tests/out.txt tests/result.txt
vim -Nu tests/vimrc -es -S tests/test_integration.vim
cat tests/out.txt
cat tests/result.txt
