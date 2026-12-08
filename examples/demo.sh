#!/bin/sh
# Примеры конфигураций: перевод в YAML и показ результата.
cd "$(dirname "$0")/.." || exit 1
for file in examples/*.conf; do
    name=$(basename "$file" .conf)
    echo "===== $file"
    python3 -m src.main -i "$file" -o "output/$name.yaml"
    cat "output/$name.yaml"
done
