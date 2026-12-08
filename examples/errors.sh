#!/bin/sh
# По одной ошибке на файл.
cd "$(dirname "$0")/.." || exit 1
for file in examples/errors/*.conf; do
    echo "===== $file"
    python3 -m src.main -i "$file" -o output/error.yaml
done
