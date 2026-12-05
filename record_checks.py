"""Создать автономную HTML-запись четырёх проверок без ключа и сети."""
import html
import json
from pathlib import Path
from assistant import Assistant, LOCAL_MESSAGE


def main():
    calls = []
    def fake_gpt(question, document):
        calls.append((question, document))
        return '[ТЕСТОВЫЙ ОТВЕТ, НЕ GPT] Курс включает 12 групповых занятий.'
    app = Assistant(public_call=fake_gpt)
    cases = [
        ('1. Общий вопрос', 'Что входит в программу курса?', None),
        ('2. Личный вопрос: согласие', 'Есть ли в моём договоре индивидуальные консультации?', 'да'),
        ('3. Личный вопрос: отказ', 'Есть ли в моём договоре индивидуальные консультации?', 'нет'),
        ('4. Смешанный вопрос', 'Что входит в программу курса и есть ли у меня скидка?', 'нет'),
    ]
    frames = []
    for title, question, consent in cases:
        lines = [title, 'Вы: ' + question]
        before_calls, before_stub = len(calls), app.stub_calls
        def ask(prompt):
            assert consent is not None, 'Неожиданный запрос согласия'
            lines.append(prompt + consent)
            return consent
        result = app.answer(question, ask=ask, show=lines.append)
        lines.append(result)
        lines.append(f'Счётчик заглушки: {before_stub} → {app.stub_calls}')
        lines.append(f'Вызовов тестового публичного обработчика: {len(calls) - before_calls}')
        frames.append('\n'.join(lines))
    assert app.stub_calls == 1 and len(calls) == 1
    assert 'Соколова' not in calls[0][1]
    assert LOCAL_MESSAGE in frames[1]
    out = Path('evidence')
    out.mkdir(exist_ok=True)
    (out / 'four-checks.txt').write_text(
        'ЗАПИСЬ ПРОВЕРОК. Публичный API подменён; настоящего вызова GPT в этой записи нет.\n\n'
        + '\n\n'.join(frames), encoding='utf-8')
    payload = json.dumps(frames, ensure_ascii=False).replace('<', '\\u003c')
    page = '''<!doctype html><html lang="ru"><meta charset="utf-8">
<title>Запись четырёх проверок</title>
<style>body{background:#121820;color:#eee;font:18px system-ui;margin:32px}pre{white-space:pre-wrap;background:#07101b;padding:24px;line-height:1.6}button{padding:10px;margin-right:8px}strong{color:#ffd580}</style>
<h1>Четыре проверки маршрутизатора</h1>
<p><strong>Тестовая запись: публичный API подменён. Реального GPT здесь нет.</strong><br>
В приложении публичная ветка вызывает GPT API; локальная — программную заглушку Qwen.</p>
<button id="prev">Назад</button><button id="toggle">Пауза</button><button id="next">Далее</button><span id="count"></span>
<pre id="screen"></pre><script>
const frames=FRAMES;let i=0,playing=true;
function render(){document.getElementById('screen').textContent=frames[i];document.getElementById('count').textContent=(i+1)+' / '+frames.length;}
document.getElementById('prev').onclick=()=>{i=(i+frames.length-1)%frames.length;render()};
document.getElementById('next').onclick=()=>{i=(i+1)%frames.length;render()};
document.getElementById('toggle').onclick=()=>{playing=!playing;document.getElementById('toggle').textContent=playing?'Пауза':'Продолжить'};
setInterval(()=>{if(playing){i=(i+1)%frames.length;render()}},7000);render();</script></html>'''
    (out / 'four-checks.html').write_text(page.replace('FRAMES', payload), encoding='utf-8')
    print('Созданы evidence/four-checks.html и evidence/four-checks.txt. Четыре проверки пройдены.')


if __name__ == '__main__':
    main()
