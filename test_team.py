import io
import json
from pathlib import Path
from uuid import uuid4
import unittest
from unittest.mock import Mock, patch

from assistant import public_handler, configure_api_key_dialog
from compare_context import checks
from team import Team, CASES, CONTRACT, REQUEST, PUBLIC


class TeamTests(unittest.TestCase):
    def app(self, result='positive'):
        return Team(test_result=result, public_call=Mock(return_value='ТЕСТОВЫЙ публичный ответ'))

    def test_key_dialog_masks_input_and_handles_cancel_or_invalid_key(self):
        for entered, accepted in [('  test-key  ', True), (None, False), ('', False), ('bad key', False), ('ключ', False)]:
            with self.subTest(accepted=accepted, entered_type=type(entered).__name__):
                tk = Mock()
                dialog = Mock()
                tk.simpledialog = dialog
                dialog.askstring.return_value = entered
                show = Mock()
                with patch.dict('sys.modules', {'tkinter': tk, 'tkinter.simpledialog': dialog}):
                    with patch.dict('os.environ', {'OPENAI_API_KEY': 'previous-key'}):
                        self.assertEqual(configure_api_key_dialog(show), accepted)
                        import os
                        self.assertEqual(os.environ['OPENAI_API_KEY'], 'test-key' if accepted else 'previous-key')
                self.assertEqual(dialog.askstring.call_args.kwargs['show'], '*')
                tk.Tk.return_value.destroy.assert_called_once()
                self.assertNotIn('test-key', str(show.call_args_list))

    def test_team_cli_opens_key_dialog_before_starting(self):
        import team
        with patch('sys.argv', ['team.py', '--key-dialog', '--model', 'test-model', '/exit']):
            with patch.dict('os.environ', {}, clear=False):
                with patch('team.configure_api_key_dialog', return_value=True) as dialog:
                    with patch('team.Team') as factory, patch('builtins.print'):
                        team.main()
                dialog.assert_called_once()
                factory.assert_called_once()
                self.assertEqual(team.os.environ['OPENAI_MODEL'], 'test-model')
        with patch('sys.argv', ['team.py', '--key-dialog', '--fresh']):
            with patch('team.configure_api_key_dialog', return_value=False):
                with patch('team.Team') as factory, patch.object(Path, 'unlink') as remove:
                    team.main()
        factory.assert_not_called()
        remove.assert_not_called()

    def test_public_api_error_explanation_and_secret_redaction(self):
        app = self.app()
        app.general.call.side_effect = RuntimeError('HTTP 401: Ключ API неверен. actual-key sk-example Bearer abc')
        with patch.dict('os.environ', {'OPENAI_API_KEY': 'actual-key'}):
            answer = app.answer('Что входит в программу курса?')
        self.assertIn('HTTP 401', answer)
        self.assertIn('Ключ API неверен', answer)
        for secret in ('actual-key', 'sk-example', 'abc'):
            self.assertNotIn(secret, answer)

    def test_network_error_explanation_hides_raw_error(self):
        app = self.app()
        app.general.call.side_effect = OSError('internal proxy secret')
        answer = app.answer('Что входит в программу курса?')
        self.assertIn('соединиться', answer)
        self.assertNotIn('internal proxy secret', answer)

    def test_conditional_handoff_and_confirmation(self):
        app = self.app()
        result = app.answer('Узнай, включены ли у меня консультации, и если да, помоги составить запрос', lambda _: 'да')
        self.assertIn('ЧЕРНОВИК', result)
        self.assertIn('45 минут', result)
        self.assertIn('одна консультация', result)
        self.assertEqual([x['role'] for x in app.trace], [CONTRACT, CONTRACT, REQUEST])
        self.assertFalse(app.memory.confirmed)
        self.assertIn('подтверждён', app.answer('/подтвердить'))
        self.assertTrue(app.memory.confirmed)
        app.general.call.assert_not_called()

    def test_negative_and_insufficient_block_draft(self):
        for case in ('negative', 'insufficient'):
            app = self.app(case)
            app.answer('/вариант ' + case)
            result = app.answer('Проверь мой договор и составь запрос', lambda _: 'да')
            self.assertNotIn('ЧЕРНОВИК', result)
            self.assertIsNone(app.memory.draft)
            self.assertEqual(app.trace[-1]['role'], REQUEST)
            self.assertEqual(app.memory.outcome['status'], 'excluded' if case == 'negative' else 'insufficient')

    def test_refusal_prevents_reads_and_calls(self):
        app = self.app()
        with patch.object(Path, 'read_text', side_effect=AssertionError('Чтение до согласия')):
            with patch.object(app.specialist, 'local_model_stub') as handler:
                result = app.answer('Мой договор, составь запрос', lambda _: 'нет')
        self.assertIn('Отказ принят', result)
        handler.assert_not_called()
        app.general.call.assert_not_called()

    def test_normal_and_timeout_stop_dependent_task(self):
        for mode in (None, 'timeout'):
            app = self.app(mode)
            result = app.answer('Мой договор: составь запрос', lambda _: 'да')
            self.assertIn('поручение остановлено', result)
            self.assertIsNone(app.memory.outcome)
            self.assertIsNone(app.memory.draft)
            self.assertEqual(app.memory.pending_task, 'draft_if_included')
            app.general.call.assert_not_called()

    def test_mixed_request_minimizes_public_payload(self):
        app = self.app()
        app.answer('Что входит в программу и есть ли у меня консультации? Я Марина, договор 047', lambda _: 'да')
        self.assertEqual([x['role'] for x in app.trace], [PUBLIC, CONTRACT, CONTRACT, REQUEST])
        question, source = app.general.call.call_args.args
        for secret in ('Марина', '047', 'private_contract', 'addendum_positive'):
            self.assertNotIn(secret, question + source)

    def test_general_sounding_personal_question(self):
        app = self.app()
        result = app.answer('Включены ли консультации?', lambda _: 'да')
        self.assertIn('одна консультация', result)
        app.general.call.assert_not_called()

    def test_short_followup_reuses_result(self):
        app = self.app()
        answer = app.answer('Мой договор', lambda _: 'да')
        self.assertIn('45 минут', answer)
        self.assertIn('15 марта 2027 года', answer)
        with patch.object(app.specialist, 'local_model_stub', side_effect=AssertionError('Повторный вызов')):
            result = app.answer('Тогда составь запрос', lambda _: self.fail('Повторное согласие'))
        self.assertIn('ЧЕРНОВИК', result)
        self.assertEqual(len(app.trace), 1)

    def test_addendum_expands_scope_and_rechecks(self):
        app = self.app()
        app.answer('/без-дополнения')
        result = app.answer('Мой договор', lambda _: 'да')
        self.assertNotIn('одна консультация', result)
        ask = Mock(return_value='да')
        result = app.answer('А по дополнению?', ask)
        ask.assert_called_once()
        self.assertIn('одна консультация', result)
        self.assertEqual(app.memory.selected_documents, CASES['positive'])

    def test_changed_conditions_invalidate_draft_and_consent(self):
        app = self.app()
        app.answer('Мой договор: составь запрос', lambda _: 'да')
        app.answer('Я уже использовала одну консультацию')
        self.assertIsNone(app.memory.draft)
        self.assertIsNone(app.memory.outcome)
        self.assertIsNone(app.memory.consent_scope)
        self.assertNotIn('подтверждён', app.answer('/подтвердить'))
        ask = Mock(return_value='да')
        result = app.answer('Продолжить', ask)
        ask.assert_called_once()
        self.assertEqual(app.memory.outcome['status'], 'insufficient')
        self.assertNotIn('ЧЕРНОВИК', result)

    def test_document_change_and_fixture_mismatch_fail_closed(self):
        app = self.app()
        app.answer('Мой договор', lambda _: 'да')
        with patch.object(app, 'scope', return_value={'new_version': True}):
            with patch.object(app.specialist, 'local_model_stub', return_value={
                'status': 'insufficient', 'basis': 'Изменённый документ', 'evidence': []}):
                ask = Mock(return_value='да')
                app.answer('Тогда составь запрос', ask)
                ask.assert_called_once()
        self.assertIsNone(app.memory.draft)
        app = self.app('positive')
        app.answer('/вариант negative')
        app.answer('Мой договор: составь запрос', lambda _: 'да')
        self.assertEqual(app.memory.outcome['status'], 'insufficient')

    def test_persistence_requires_new_consent(self):
        scratch = Path(__file__).resolve().parent / '.local'
        scratch.mkdir(exist_ok=True)
        path = scratch / ('test-session-' + uuid4().hex + '.json')
        try:
            app = Team(test_result='positive', state_path=path)
            app.answer('Мой договор: составь запрос', lambda _: 'да')
            restored = Team(state_path=path)
            self.assertEqual(restored.memory.pending_task, 'client_review')
            self.assertIsNotNone(restored.memory.outcome)
            self.assertIsNone(restored.memory.consent_scope)
            ask = Mock(return_value='да')
            result = restored.answer('Тогда составь запрос', ask)
            ask.assert_called_once()
            self.assertIn('поручение остановлено', result)
            self.assertIsNone(restored.memory.draft)
        finally:
            path.unlink(missing_ok=True)
            path.with_suffix('.tmp').unlink(missing_ok=True)

    def test_explicit_revocation_clears_derived_data(self):
        app = self.app()
        app.answer('Мой договор: составь запрос', lambda _: 'да')
        app.answer('/отказ')
        self.assertIsNone(app.memory.outcome)
        self.assertIsNone(app.memory.draft)
        self.assertIsNone(app.memory.pending_task)

    def test_metrics_forwarded_from_real_api_shape(self):
        response = io.BytesIO(json.dumps({'model': 'example', 'usage': {'input_tokens': 100, 'output_tokens': 30},
            'output': [{'type': 'message', 'content': [{'type': 'output_text', 'text': 'Ответ'}]}]}).encode())
        with patch.dict('os.environ', {'OPENAI_API_KEY': 'test-key', 'OPENAI_MODEL': 'example'}):
            with patch('assistant.urlopen', return_value=response):
                result = public_handler('Общий вопрос', 'Открытый текст', with_metrics=True)
        self.assertEqual(result['usage']['input_tokens'], 100)
        self.assertGreaterEqual(result['elapsed_seconds'], 0)
        self.assertEqual(result['answer'], 'Ответ')

    def test_comparison_quality_checks_reject_lost_condition(self):
        self.assertFalse(all(checks('Консультации включены.').values()))
        self.assertTrue(all(checks('В стандартную программу не входят. Договор и дополнения определяют право. Проверьте черновик. [Источник](documents/public_service.json#4)').values()))


if __name__ == '__main__':
    unittest.main()
