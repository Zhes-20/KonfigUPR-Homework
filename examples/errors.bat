@echo off
rem По одной ошибке на файл.
chcp 65001 > nul
cd /d "%~dp0.."
for %%F in (examples\errors\*.conf) do (
  echo ===== %%F
  python -m src.main -i %%F -o output\error.yaml
)
