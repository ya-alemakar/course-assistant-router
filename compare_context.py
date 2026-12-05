"""Два вызова внешнего API: одинаковый публичный вопрос, полный и сокращённый контекст."""
import json
import os
from pathlib import Path
from assistant import public_handler
from team import PUBLIC_QUERY, public_context


def checks(answer):
    text = answer.lower().replace('ё', 'е')
    return {
        'standard_exclusion': 'не вход' in text and 'стандарт' in text,
        'personal_condition': 'договор' in text and 'дополнени' in text,
        'source_reference': 'documents/public_service.json' in text,
        'review_before_request': any(x in text for x in ('провер', 'подтверд')),
    }


def compare(call=public_handler):
    question = PUBLIC_QUERY + ' Сохрани условия из пунктов 4–5 и дай ссылку [Источник](documents/public_service.json#4).'
    rows = []
    configured = bool(os.environ.get('OPENAI_API_KEY') and os.environ.get('OPENAI_MODEL'))
    for label, full in [('full', True), ('selected', False)]:
        context = public_context(full)
        row = {'variant': label, 'context_chars': len(context), 'elapsed_seconds': None,
               'usage': None, 'answer': None, 'checks': None}
        if not configured and call is public_handler:
            row['status'] = 'not_configured'
            row['reason'] = 'OPENAI_API_KEY и/или OPENAI_MODEL не заданы. Вызова сервиса не было; метрики и качество ответа не измерены.'
        else:
            try:
                result = call(question, context, with_metrics=True)
                row.update(result)
                row['checks'] = checks(result['answer'])
                row['status'] = 'received'
            except (RuntimeError, OSError, ValueError):
                row['status'] = 'api_error'
                row['reason'] = 'Вызов не завершился успешно. Текст ответа, метрики и качество недоступны; проверьте diagnose_api.py.'
        rows.append(row)
    report = {'question': question, 'private_documents_used': False,
              'method': 'По одному последовательному вызову на вариант. Время клиентское, включает сеть; выводы о скорости по одной паре не обобщаются. checks — лексическая проверка, нужен просмотр ответа.',
              'rows': rows}
    output = Path(__file__).resolve().parent / 'evidence' / 'context-comparison.json'
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    return report


if __name__ == '__main__':
    print(json.dumps(compare(), ensure_ascii=False, indent=2))
