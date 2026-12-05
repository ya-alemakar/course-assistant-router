# Пример без ключей и секретов. Выполните в PowerShell:
$env:OPENAI_MODEL = 'gpt-4.1-mini'
$env:OPENAI_BASE_URL = 'https://api.openai.com/v1'
# Ключ вводится в отдельном окне и не сохраняется в файле.
python assistant.py --key-dialog
