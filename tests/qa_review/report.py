"""What is printed of a session. It says what happened, and judges nothing."""

import json
import re

from qa_review.events import Asked

E_MAIL = re.compile(r'[\w.+-]+@[\w-]+\.[\w.]*\w')


def say(text: str) -> None:
    """Prints `text` without the e-mail addresses in it: the user's can be in what a session says."""
    print(E_MAIL.sub('<e-mail>', text), flush=True)


def shown(messages: list[str], asked: Asked, cost: float | None, seconds: float, changed: str, kept: str) -> str:
    """The text for one session, which was sent `messages`, took `seconds` and `changed` this in the material. `cost` is in
    US dollars, as Claude Code counted them, or None when it gave no count. `kept` says where the material as it left it
    is, or why it isn't kept."""
    lines = []
    for number, (message, answer) in enumerate(zip(messages, asked.answers, strict=False), 1):
        lines += ['', 'Message %d: %s' % (number, message), '', 'Answer %d:' % number, answer]
    if asked.failure:
        number = len(asked.answers) + 1
        lines += ['', 'Message %d: %s' % (number, messages[number - 1])]
        lines += ['', 'NO ANSWER to message %d of %d: %s' % (number, len(messages), asked.failure)]
    wrong = sum(bool(call.error) for call in asked.calls)
    lines += ['', '%d calls, %d with an error:' % (len(asked.calls), wrong)]
    for number, call in enumerate(asked.calls, 1):
        lines.append('%3d. %s %s' % (number, call.tool, json.dumps(call.arguments, ensure_ascii=False)))
        if call.error:
            lines.append('     ERROR: ' + call.error)
    lines += [
        '',
        'Model: ' + (asked.model or 'none ran'),
        'Cost: ' + ('not known, as Claude Code gave none' if cost is None else '%.2f US dollars' % cost),
        'Time: %.0f s' % seconds,
        'What changed in the material: ' + changed,
        'The material as Claude left it: ' + kept,
    ]
    return '\n'.join(lines)
