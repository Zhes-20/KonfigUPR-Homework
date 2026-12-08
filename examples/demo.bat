@echo off
rem Примеры конфигураций: перевод в YAML и показ результата.
chcp 65001 > nul
cd /d "%~dp0.."
for %%F in (examples\*.conf) do (
  echo ===== %%F
  python -m src.main -i %%F -o output\%%~nF.yaml
  type output\%%~nF.yaml
)
