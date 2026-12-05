"""Три роли, адресные передачи и локальная память. Python 3.10+, без пакетов."""
import argparse
from dataclasses import asdict, dataclass, field
from hashlib import sha256
import json
import os
from pathlib import Path
import re

from assistant import DOCUMENTS, LOCAL_MESSAGE, canonical_question, public_handler, configure_api_key_dialog

ROOT = Path(__file__).resolve().parent
CASES = {
    'positive': ['private_contract.txt', 'addendum_positive.txt'],
    'negative': ['private_contract.txt', 'addendum_negative.txt'],
    'insufficient': ['private_contract.txt', 'missing_addendum.txt'],
}
PUBLIC = 'Общий консультант'
CONTRACT = 'Специалист по договору'
REQUEST = 'Помощник по обращению'
PUBLIC_QUERY = 'Входят ли индивидуальные консультации в стандартную программу и как запросить консультацию?'


def norm(text):
    return re.sub(r'\s+', ' ', text.lower().replace('ё', 'е')).strip()


def public_error_message(error):
    if isinstance(error, RuntimeError):
        # public_handler уже преобразует HTTPError в очищенное пояснение.
        detail = str(error)
        key = os.environ.get('OPENAI_API_KEY', '').strip()
        if key:
            detail = detail.replace(key, '[ключ скрыт]')
        detail = re.sub(r'sk-[A-Za-z0-9_-]+', '[ключ скрыт]', detail)
        detail = re.sub(r'(?i)Bearer\s+\S+', 'Bearer [скрыто]', detail)
        return 'Ошибка внешнего API: ' + detail[:1000]
    if isinstance(error, OSError):
        return 'Не удалось соединиться с внешним API. Проверьте интернет, прокси и OPENAI_BASE_URL. Для диагностики: python diagnose_api.py'
    return 'API вернул некорректный ответ. Проверьте совместимость сервиса с Responses API.'


def public_context(full=False):
    card = json.loads((DOCUMENTS / 'public_service.json').read_text(encoding='utf-8'))
    if not full:
        card['sections'] = {k: v for k, v in card['sections'].items() if k in {'4', '5'}}
    return json.dumps(card, ensure_ascii=False)


@dataclass
class Memory:
    topic: str = 'individual_consultation'
    selected_documents: list = field(default_factory=lambda: CASES['positive'].copy())
    conditions: str = ''
    consent_scope: dict | None = None
    outcome: dict | None = None
    pending_task: str | None = None
    draft: str | None = None
    confirmed: bool = False


class GeneralConsultant:
    def __init__(self, call):
        self.call = call

    def run(self, canonical, context):
        # Только канонический публичный вопрос + выбранные открытые пункты.
        return self.call(canonical, context)


class ContractSpecialist:
    def __init__(self, test_result=None):
        self.test_result = test_result

    def local_model_stub(self, payload):
        # FUTURE_QWEN_CALL: локальный клиент Qwen получает только payload.
        # Здесь должны появиться таймаут, проверка JSON-схемы и оснований ответа.
        # Никакого fallback во внешнюю модель при недоступности Qwen.
        if self.test_result == 'timeout':
            raise TimeoutError('Учебная имитация отсутствия ответа Qwen')
        if self.test_result is None:
            return {'status': 'unavailable', 'message': LOCAL_MESSAGE}
        fixture = json.loads((ROOT / 'fixtures' / (self.test_result + '.json')).read_text(encoding='utf-8'))
        hashes = {k: sha256(v.encode('utf-8')).hexdigest() for k, v in payload['documents'].items()}
        if hashes != fixture['document_hashes'] or payload['conditions']:
            return {'status': 'insufficient', 'label': 'ТЕСТОВЫЙ ОТВЕТ ЗАГЛУШКИ',
                    'basis': 'Документы или исходные условия отличаются от подготовленного теста. Нужна новая проверка.',
                    'evidence': []}
        return fixture['result']


class RequestAssistant:
    def explain(self, result):
        explanation = result.get('message') or result['basis']
        if result['status'] == 'included':
            explanation += f". Продолжительность: {result['minutes']} минут. Использовать до {result['deadline']}."
        return explanation

    def run(self, result):
        if result['status'] != 'included':
            return self.explain(result)
        # FUTURE_QWEN_DRAFT: после подключения Qwen допустим тот же минимальный итог.
        # Имя, текст договора и история для шаблона не нужны.
        template = (DOCUMENTS / 'request_template.txt').read_text(encoding='utf-8')
        return template.format(basis=result['basis'], minutes=result['minutes'], deadline=result['deadline'])


class Team:
    def __init__(self, *, public_call=public_handler, test_result=None, state_path=None):
        if test_result not in {None, 'positive', 'negative', 'insufficient', 'timeout'}:
            raise ValueError('Неизвестный тестовый результат')
        self.state_path = Path(state_path) if state_path else None
        self.memory = Memory()
        if self.state_path and self.state_path.exists():
            self.memory = Memory(**json.loads(self.state_path.read_text(encoding='utf-8')))
            # Согласие и результаты прошлого процесса не дают права на новое чтение.
            self.memory.consent_scope = None
        if not self.memory.selected_documents or any(
                name not in {n for docs in CASES.values() for n in docs}
                for name in self.memory.selected_documents):
            raise ValueError('Выбраны неизвестные документы')
        self.general = GeneralConsultant(public_call)
        self.specialist = ContractSpecialist(test_result)
        self.request = RequestAssistant()
        self.trace = []

    def event(self, role, action, sources=(), handler=None, fields=()):
        self.trace.append({'role': role, 'action': action, 'sources': list(sources),
                           'handler': handler, 'fields': list(fields)})

    def save(self):
        if self.state_path:
            self.state_path.parent.mkdir(parents=True, exist_ok=True)
            temp = self.state_path.with_suffix('.tmp')
            temp.write_text(json.dumps(asdict(self.memory), ensure_ascii=False, indent=2), encoding='utf-8')
            temp.replace(self.state_path)

    def scope(self):
        versions = {}
        for name in self.memory.selected_documents:
            path = DOCUMENTS / name
            stat = path.stat() if path.exists() else None
            versions[name] = [stat.st_mtime_ns, stat.st_size] if stat else None
        return {'documents': versions, 'conditions': self.memory.conditions,
                'topic': self.memory.topic, 'purpose': 'check_entitlement_and_prepare_draft'}

    def invalidate(self):
        self.memory.consent_scope = None
        self.memory.outcome = None
        self.memory.draft = None
        self.memory.confirmed = False

    def check_contract(self, ask):
        scope = self.scope()
        if self.memory.consent_scope != scope:
            self.invalidate()
            self.event(CONTRACT, 'request_consent', self.memory.selected_documents,
                       fields=['documents', 'conditions', 'topic', 'purpose'])
            consent = ask('Разрешить локальную проверку документов ' + ', '.join(self.memory.selected_documents)
                          + ' и условий ' + (self.memory.conditions or 'без дополнительных уточнений')
                          + ' для определения права и подготовки черновика? [да/нет]: ')
            if norm(consent) not in {'да', 'д', 'yes', 'y'}:
                self.memory.pending_task = None
                self.event(REQUEST, 'refusal_explanation')
                return 'Отказ принят. Документы не прочитаны, обработчики не вызваны. Можно обсудить открытую программу.'
            self.memory.consent_scope = scope
        if self.memory.outcome:
            return None
        documents = {}
        for name in self.memory.selected_documents:
            path = DOCUMENTS / name
            if path.exists():
                documents[name] = path.read_text(encoding='utf-8')
        self.event(CONTRACT, 'check', self.memory.selected_documents, 'Qwen stub',
                   ['topic', 'documents', 'conditions'])
        try:
            result = self.specialist.local_model_stub({'topic': self.memory.topic,
                                                       'documents': documents,
                                                       'conditions': self.memory.conditions})
        except (TimeoutError, ConnectionError, OSError):
            result = {'status': 'unavailable', 'message': 'Закрытый обработчик не ответил. Повторите проверку позже.'}
        self.memory.outcome = result
        if result['status'] == 'unavailable':
            # Не кэшируем недоступность: следующая реплика может повторить проверку.
            self.memory.outcome = None
            self.event(REQUEST, 'blocked_explanation', handler='local code', fields=['status', 'message'])
            return result['message'] + ' Зависимое поручение остановлено; черновик не создан.'
        return None

    def answer(self, message, ask=input):
        self.trace = []
        try:
            return self._answer(message, ask)
        finally:
            self.save()

    def _answer(self, message, ask):
        text = norm(message)
        if text in {'/отказ', 'не согласен', 'не согласна', 'отказываюсь', 'не обрабатывайте документы'} or any(
                phrase in text for phrase in ('отказываюсь от обработки', 'не разрешаю обработку', 'отзываю согласие')):
            self.invalidate()
            self.memory.pending_task = None
            self.event(REQUEST, 'consent_revoked')
            return 'Отказ принят. Согласие, вывод и черновик очищены. Новых обращений к обработчикам нет.'
        if text == '/подтвердить':
            if not self.memory.draft:
                return 'Сначала подготовьте и проверьте черновик.'
            if self.memory.consent_scope != self.scope():
                self.invalidate()
                return 'Условия изменились. Нужно заново проверить право и подготовить черновик.'
            self.memory.confirmed = True
            self.memory.pending_task = None
            self.event(REQUEST, 'client_confirmed', fields=['draft'])
            return 'Черновик подтверждён клиентом. Отправки нет.'
        if text.startswith('/вариант '):
            case = text.split()[-1]
            if case not in CASES:
                return 'Варианты: positive, negative, insufficient.'
            self.memory.selected_documents = CASES[case].copy()
            self.invalidate()
            return 'Выбраны документы: ' + ', '.join(self.memory.selected_documents) + '. Для продолжения потребуется новое согласие.'
        if text == '/без-дополнения':
            self.memory.selected_documents = ['private_contract.txt']
            self.invalidate()
            return 'Выбран только договор. Без дополнения итоговое право не подтверждаем.'
        changed = text.startswith('/условия ') or any(w in text for w in (
            'уже использовал', 'другой договор', 'изменилась дата', 'изменились условия', 'скидк')) or (
                'друг' in text and 'договор' in text)
        if changed:
            self.memory.conditions = message.removeprefix('/условия ').strip()
            self.invalidate()
            self.memory.pending_task = self.memory.pending_task or 'check_entitlement'
            self.event('Маршрутизатор', 'conditions_changed', fields=['conditions', 'pending_task'])
            return 'Исходные условия изменены; прежний вывод и черновик сброшены. Уточните комплект через /вариант, затем напишите «Продолжить»: понадобится согласие на новый объём обработки.'

        # Только явно распознанная общая часть превращается в безопасный канонический запрос.
        public_question = canonical_question(message)
        public_fragment = any(w in text for w in ('что входит в программу', 'стандартную программу', 'правила консультаций'))
        personal = any(w in text for w in ('у меня', 'мне', 'моем', 'моему', 'мой', 'мои', 'договор', 'дополнени', 'включены ли консультации', 'включены ли индивидуальные'))
        # Формально общий вопрос о включении может требовать личного договора.
        personal = personal or ('консультаци' in text and 'включен' in text and not public_fragment)
        draft_wanted = any(w in text for w in ('составь', 'составить', 'подготовь', 'помоги', 'запрос на'))
        continuation = text in {'продолжить', 'тогда составь запрос', 'а по дополнению?', 'а по дополнению'}
        outputs = []
        if public_question or public_fragment:
            canonical = public_question or PUBLIC_QUERY
            self.event(PUBLIC, 'explain_public', ['public_service.json'], 'external Responses API',
                       ['canonical_question', 'public_source'])
            try:
                outputs.append(self.general.run(canonical, public_context(full=True)))
            except (RuntimeError, OSError, ValueError) as error:
                outputs.append(public_error_message(error))
            if not (personal or draft_wanted):
                return '\n\n'.join(outputs)
        if not (personal or draft_wanted or continuation):
            self.event('Маршрутизатор', 'clarification_required')
            return 'Уточните: нужна открытая программа, проверка включённых консультаций или черновик запроса? Исходная реплика никуда не передана.'
        if 'дополнени' in text and self.memory.selected_documents == ['private_contract.txt']:
            self.memory.selected_documents = CASES['positive'].copy()
            self.invalidate()
        if draft_wanted:
            self.memory.pending_task = 'draft_if_included'
        elif not self.memory.pending_task:
            self.memory.pending_task = 'check_entitlement'
        stopped = self.check_contract(ask)
        if stopped:
            outputs.append(stopped)
            return '\n\n'.join(outputs)
        result = self.memory.outcome
        label = result.get('label', '')
        drafting = result['status'] == 'included' and self.memory.pending_task == 'draft_if_included'
        sources = result.get('evidence', []) + (['request_template.txt'] if drafting else [])
        self.event(REQUEST, 'receive_outcome', sources, 'local template' if drafting else 'local code',
                   ['status', 'basis', 'evidence', 'minutes', 'deadline'])
        if drafting:
            self.memory.draft = self.request.run(result)
            self.memory.pending_task = 'client_review'
            outputs.append(label + '\nЧЕРНОВИК:\n' + self.memory.draft
                           + '\nПроверьте основание и заполните поля. Для подтверждения: /подтвердить.')
        else:
            outputs.append(label + '\n' + self.request.explain(result))
            if result['status'] != 'included' or self.memory.pending_task != 'client_review':
                self.memory.pending_task = None
            if result['status'] == 'included':
                outputs.append('Можно продолжить: «Тогда составь запрос».')
            elif result['status'] == 'insufficient':
                self.memory.pending_task = 'await_documents_or_clarification'
        return '\n\n'.join(outputs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('question', nargs='?')
    parser.add_argument('--test-result', choices=['positive', 'negative', 'insufficient', 'timeout'])
    parser.add_argument('--case', choices=list(CASES))
    parser.add_argument('--state', default=str(ROOT / '.local' / 'session.json'))
    parser.add_argument('--fresh', action='store_true', help='Начать новую память в выбранном файле')
    parser.add_argument('--key-dialog', action='store_true', help='Вставить API-ключ в отдельном скрытом окне, как в Лайт')
    parser.add_argument('--model', help='Имя внешней модели; переопределяет OPENAI_MODEL')
    parser.add_argument('--trace', action='store_true', help='Показывать технический журнал ролей после ответа')
    args = parser.parse_args()
    if args.model:
        os.environ['OPENAI_MODEL'] = args.model.strip()
    if args.key_dialog and not configure_api_key_dialog():
        return
    if args.fresh:
        Path(args.state).unlink(missing_ok=True)
    app = Team(test_result=args.test_result, state_path=args.state)
    if args.case:
        app.answer('/вариант ' + args.case)
    print('Три роли. /exit — выход; /отказ — отозвать согласие; /подтвердить — утвердить черновик.')
    if args.test_result:
        print('ТЕСТОВЫЙ РЕЖИМ: ответы закрытого обработчика заранее заданы, это не вывод Qwen.')
    while True:
        try:
            message = args.question or input('\nВы: ')
            if norm(message) == '/exit':
                break
            print(app.answer(message))
            if args.trace:
                print(json.dumps(app.trace, ensure_ascii=False, indent=2))
            if args.question:
                break
        except (EOFError, KeyboardInterrupt):
            break


if __name__ == '__main__':
    main()
