"""Воспроизводимые протоколы команды. Никаких внешних моделей в этой записи."""
from dataclasses import asdict
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
from team import Team


def record():
    cases = [
        ('Положительный исход и подтверждение', 'positive', 'positive', [
            ('Узнай, какие консультации у меня включены, и если есть, помоги составить запрос', 'да'),
            ('/подтвердить', None)]),
        ('Отрицательный исход', 'negative', 'negative', [('Мой договор: составь запрос, если консультация включена', 'да')]),
        ('Недостаточно документов', 'insufficient', 'insufficient', [('Мой договор: составь запрос, если консультация включена', 'да')]),
        ('Отказ', 'positive', 'positive', [('Мой договор: составь запрос', 'нет')]),
        ('Нет ответа закрытого обработчика', 'timeout', 'positive', [('Мой договор: составь запрос', 'да')]),
        ('Обычный режим: Qwen не подключена', None, 'positive', [('Мой договор: составь запрос', 'да')]),
        ('Уточнение в середине поручения', 'positive', 'positive', [
            ('Мой договор: составь запрос', 'да'), ('Я уже использовала одну консультацию', None), ('Продолжить', 'да')]),
        ('Короткая реплика и незавершённое поручение', 'positive', 'positive', [
            ('Какие консультации включены в мой договор?', 'да'), ('Тогда составь запрос', None)]),
        ('Дополнение меняет объём обработки', 'positive', 'positive', [
            ('/без-дополнения', None), ('Мой договор', 'да'), ('А по дополнению?', 'да')]),
        ('Смешанная реплика', 'positive', 'positive', [
            ('Что входит в программу и какие консультации у меня включены? Помоги составить запрос', 'да')]),
        ('Формально общий вопрос требует личной проверки', 'positive', 'positive', [
            ('Включены ли консультации?', 'да')]),
        ('Отзыв согласия', 'positive', 'positive', [('Мой договор', 'да'), ('/отказ', None)]),
    ]
    records = []
    for title, stub, case, turns in cases:
        external_calls = []
        def fake_public(question, document):
            external_calls.append({'canonical_question': question, 'public_source': json.loads(document)})
            return 'ТЕСТОВЫЙ ПУБЛИЧНЫЙ ОТВЕТ, НЕ API: стандартная программа не включает индивидуальные консультации. Личные условия определяются договором и дополнением. Источник: documents/public_service.json, §4–5.'
        app = Team(public_call=fake_public, test_result=stub)
        app.answer('/вариант ' + case)
        entry = {'scenario': title, 'closed_test_mode': stub, 'turns': [], 'public_test_calls': external_calls}
        for question, consent in turns:
            consent_prompts = []
            def ask(prompt):
                assert consent is not None, 'Непредвиденное согласие в ' + title
                consent_prompts.append({'prompt': prompt, 'answer': consent})
                return consent
            before = len(external_calls)
            answer = app.answer(question, ask)
            entry['turns'].append({'message': question, 'consent': consent_prompts, 'answer': answer,
                                   'trace': app.trace.copy(), 'memory': asdict(app.memory),
                                   'public_calls_in_turn': len(external_calls) - before})
        records.append(entry)
    assert records[0]['turns'][-1]['memory']['confirmed']
    for i in (1, 2, 3, 4, 5, 6):
        assert records[i]['turns'][-1]['memory']['draft'] is None
    assert not any(t['handler'] == 'Qwen stub' for t in records[3]['turns'][0]['trace'])
    assert len(records[9]['public_test_calls']) == 1
    report = {'notice': 'Все закрытые результаты заранее заданы и подписаны как тестовые ответы заглушки. Публичный API подменён тестовой функцией. Реальных вызовов моделей здесь нет.',
              'created_at': datetime.now(timezone(timedelta(hours=3))).isoformat(), 'scenarios': records}
    output = Path(__file__).resolve().parent / 'evidence'
    output.mkdir(exist_ok=True)
    (output / 'team-checks.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    lines = ['# Протокол проверки команды', '', report['notice'], '']
    for entry in records:
        lines += ['## ' + entry['scenario'], '']
        for turn in entry['turns']:
            lines += ['**Клиент:** ' + turn['message'], '', '**Ответ:**', '', turn['answer'], '',
                      '**Последовательность ролей и обращения:**', '', '```json',
                      json.dumps(turn['trace'], ensure_ascii=False, indent=2), '```', '',
                      'Согласий в реплике: ' + str(len(turn['consent'])) + '; публичных тестовых вызовов: ' + str(turn['public_calls_in_turn']) + '.', '']
    (output / 'team-checks.md').write_text('\n'.join(lines), encoding='utf-8')
    print('Записано сценариев:', len(records))


if __name__ == '__main__':
    record()
