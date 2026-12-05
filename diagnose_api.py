"""Проверка соединения без ключа, документов и платных вызовов модели."""
import os
import argparse
from urllib.parse import urlsplit
from urllib.request import Request, getproxies, urlopen
from urllib.error import HTTPError, URLError


def safe_host(value):
    try:
        parts = urlsplit(value if '://' in value else 'http://' + value)
        return parts.hostname or '(не определён)'
    except ValueError:
        return '(неверный адрес)'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-key', action='store_true', help='Проверить ключ через GET /models без вызова модели')
    args = parser.parse_args()
    base = os.environ.get('OPENAI_BASE_URL', 'https://api.openai.com/v1').rstrip('/')
    print('Хост API:', safe_host(base))
    print('Модель:', os.environ.get('OPENAI_MODEL', '(не задана)'))
    proxies = getproxies()
    for scheme in ('http', 'https', 'all'):
        if proxies.get(scheme):
            print(f'Прокси {scheme}:', safe_host(proxies[scheme]))
    if not any(proxies.get(s) for s in ('http', 'https', 'all')):
        print('Прокси Python: не обнаружен')
    headers = {'User-Agent': 'LocalModel-Diagnostic/1.0', 'Accept': 'application/json'}
    if args.check_key:
        key = os.environ.get('OPENAI_API_KEY', '').strip()
        if not key:
            print('Ключ OPENAI_API_KEY не задан.')
            return
        if any(ord(char) < 33 or ord(char) > 126 for char in key):
            print('Ключ содержит пробелы или недопустимые символы. Введите его заново.')
            return
        headers['Authorization'] = 'Bearer ' + key
        print('Тест: GET /models с ключом, без вызова модели. Ключ в выводе скрыт.')
    else:
        print('Тест: GET /models без ключа. Ответ 401 ожидаем для OpenAI.')
    if not base.startswith('https://'):
        print('Проверка отменена: нужен адрес HTTPS.')
        return
    try:
        request = Request(base + '/models', headers=headers)
        with urlopen(request, timeout=15) as response:
            print('HTTP:', response.status)
            if args.check_key:
                import json
                data = json.load(response)
                model = os.environ.get('OPENAI_MODEL', '').strip()
                available = any(item.get('id') == model for item in data.get('data', []))
                print('Указанная модель есть в списке:', 'да' if available else 'нет')
    except HTTPError as error:
        print('HTTP:', error.code)
        print('Формат:', error.headers.get_content_type())
        from assistant import explain_api_error
        print(explain_api_error(error))
        error.close()
    except (URLError, OSError, ValueError) as error:
        print('Ошибка соединения:', type(error).__name__)
    print('Документы не отправлялись. Вызовов модели не было.')


if __name__ == '__main__':
    main()
