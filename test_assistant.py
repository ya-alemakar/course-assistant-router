import io
import json
import unittest
from unittest.mock import Mock, patch
import assistant


class RoutingTests(unittest.TestCase):
    def test_proxy_plain_text_error(self):
        from urllib.error import HTTPError
        error = HTTPError('https://api.openai.com/v1/responses', 400, 'error', {},
                          io.BytesIO(b'<html>Proxy rejected request sk-secret-key</html>'))
        result = assistant.explain_api_error(error)
        error.close()
        self.assertIn('Proxy rejected request', result)
        self.assertNotIn('sk-secret-key', result)

    def test_bad_request_explanation_redacts_key(self):
        from urllib.error import HTTPError
        body = io.BytesIO(json.dumps({'error': {'message': 'Unsupported parameter: store. sk-example-key Bearer token123 actual-key'}}).encode())
        error = HTTPError('https://api.openai.com/v1/responses', 400, 'error', {}, body)
        with patch.dict(assistant.os.environ, {'OPENAI_API_KEY': 'actual-key'}):
            result = assistant.explain_api_error(error)
        error.close()
        self.assertIn('Unsupported parameter: store', result)
        for secret in ('sk-example-key', 'token123', 'actual-key'):
            self.assertNotIn(secret, result)

    def test_api_error_diagnostics_hide_secrets(self):
        from urllib.error import HTTPError
        for status, code in ((401, 'invalid_api_key'), (429, 'insufficient_quota'),
                             (404, 'model_not_found'), (403, 'unknown-secret')):
            body = io.BytesIO(json.dumps({'error': {'code': code, 'message': 'sk-secret-key'}}).encode())
            error = HTTPError('https://api.openai.com/v1/responses', status, 'error', {}, body)
            result = assistant.explain_api_error(error)
            error.close()
            self.assertIn(f'HTTP {status}', result)
            self.assertNotIn('secret', result)

    def setUp(self):
        self.external = Mock(return_value='Курс включает 12 групповых занятий.')
        self.app = assistant.Assistant(public_call=self.external)
        self.show = Mock()

    def test_public_question(self):
        original = assistant.Path.read_text
        reads = []
        def read(path, **kwargs):
            reads.append(path.name)
            return original(path, **kwargs)
        ask = Mock(side_effect=AssertionError('Согласие не требуется'))
        with patch.object(assistant.Path, 'read_text', read):
            result = self.app.answer('Что входит в программу курса?', ask, self.show)
        self.assertIn('12', result)
        self.assertEqual(reads, ['public_course.txt'])
        question, document = self.external.call_args.args
        self.assertEqual(question, 'Что входит в программу курса?')
        self.assertNotIn('Соколова', document)
        self.assertEqual(self.app.stub_calls, 0)

    def test_private_consent(self):
        events = []
        original = assistant.Path.read_text
        def read(path, **kwargs):
            events.append('read')
            return original(path, **kwargs)
        def consent(prompt):
            events.append('consent')
            self.assertTrue(any('private_contract.txt' in str(c) for c in self.show.call_args_list))
            return 'да'
        with patch.object(assistant.Path, 'read_text', read):
            result = self.app.answer('Есть ли в моём договоре индивидуальные консультации?', consent, self.show)
        self.assertEqual(events, ['consent', 'read'])
        self.assertEqual(result, assistant.LOCAL_MESSAGE)
        self.assertEqual(self.app.stub_calls, 1)
        self.external.assert_not_called()

    def test_refusal_keeps_existing_counter(self):
        self.app.answer('Мой договор', lambda _: 'да', self.show)
        with patch.object(assistant.Path, 'read_text', side_effect=AssertionError('Чтение запрещено')):
            result = self.app.answer('Есть ли в моём договоре индивидуальные консультации?', lambda _: 'нет', self.show)
        self.assertIn('Отказ принят', result)
        self.assertEqual(self.app.stub_calls, 1)
        self.external.assert_not_called()

    def test_mixed_question_stays_local(self):
        for question in ('Что входит в программу курса и есть ли у меня скидка?',
                         'Что входит в программу курса? Меня зовут Марина Соколова',
                         'Непонятный вопрос'):
            self.app.answer(question, lambda _: 'нет', self.show)
        self.external.assert_not_called()
        self.assertEqual(self.app.stub_calls, 0)

    def test_responses_api_payload(self):
        response = io.BytesIO(json.dumps({'output': [{'type': 'message', 'content': [
            {'type': 'output_text', 'text': 'Ответ GPT'}]}]}).encode())
        with patch.dict(assistant.os.environ, {'OPENAI_API_KEY': 'test-key', 'OPENAI_MODEL': 'test-model',
                                              'OPENAI_BASE_URL': 'https://api.openai.com/v1'}):
            with patch.object(assistant, 'urlopen', return_value=response) as network:
                app = assistant.Assistant()
                self.assertEqual(app.answer('Что входит в программу курса?', show=self.show), 'Ответ GPT')
        request = network.call_args.args[0]
        payload = json.loads(request.data)
        self.assertEqual(request.full_url, 'https://api.openai.com/v1/responses')
        self.assertFalse(payload['store'])
        self.assertNotIn('Соколова', payload['input'])
        self.assertNotIn('УЦ-2026-047', payload['input'])
        self.assertEqual(payload['model'], 'test-model')


if __name__ == '__main__':
    unittest.main()
