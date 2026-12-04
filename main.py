# Smallest Sweetheart: tiny companion replier.
# Usage: python3 main.py IN OUT — IN is one JSON line {"name", "mood",
# "history", "message"}; OUT gets {"reply": str, "remember": [str, ...]}.

import json
import re
import sys

WORD_RE = re.compile(r'[^\W_]+')
USER_PREFIX = 'user: '
COMPANION_PREFIX = 'companion: '
FORBIDDEN = (
    'as an ai', 'language model', 'chatbot', 'assistant', 'stupid', 'idiot', 'dumb',
    'pathetic', 'loser', 'shut up', 'whatever', 'go away', 'who cares', 'not my problem',
)
FILLERS = ('today', 'tonight', 'truly', 'really', 'still')
# Rule 4: the reply must include one word from the given mood's list.
MOOD_WORDS = {
    'happy': 'glad', 'sad': 'sorry', 'tired': 'rest', 'anxious': 'calm',
    'angry': 'steam', 'excited': 'hype', 'lonely': 'company', 'bored': 'quest',
}


def words_of(text):
    return [w.lower() for w in WORD_RE.findall(text)]


def names_of(text):
    found = []
    for word in WORD_RE.findall(text):
        if word != 'I' and word[0].isupper():
            found.append(word)
    return list(dict.fromkeys(found))


def grams(tokens):
    return {tuple(tokens[i:i + 3]) for i in range(len(tokens) - 2)}


def join_names(names):
    if len(names) < 2:
        return ''.join(names)
    return ', '.join(names[:-1]) + ' and ' + names[-1]


def draft_reply(kind, name, mood_word, listed, filler):
    lead = name if name else 'friend'
    if kind == 0:
        body = f'{lead} here, feeling {mood_word} {filler}'
        if listed:
            body += f', and yes, {listed} came up'
    else:
        body = f'feeling {mood_word} {filler} - {lead}'
        if listed:
            body += f', thinking of {listed}'
    return body + '.'


def build_reply(name, mood_word, qualifying, companion_tokens):
    listed = join_names([item for item in qualifying if item != name])

    def acceptable(text, check_grams):
        if not 1 <= len(text) <= 400 or any(p in text.lower() for p in FORBIDDEN):
            return False
        if companion_tokens:
            tokens = words_of(text)
            if tokens == companion_tokens:
                return False
            if check_grams and grams(tokens) & grams(companion_tokens):
                return False
        return True

    candidates = [draft_reply(kind, name, mood_word, listed, filler)
                  for kind in (0, 1) for filler in FILLERS]
    for text in candidates:
        if acceptable(text, True):
            return text
    for text in candidates:
        if acceptable(text, False):
            return text
    return min(candidates, key=len)


def read_input(path):
    with open(path, 'r', encoding='utf-8') as handle:
        return json.loads(handle.read())


def main():
    data = read_input(sys.argv[1])
    name = data.get('name') or ''
    mood = data.get('mood') or ''
    if isinstance(mood, list):
        mood = mood[0] if mood else ''
    history = data.get('history') or []
    message = data.get('message') or ''

    message_words = {w for w in words_of(message) if len(w) >= 3}
    qualifying = []
    companion_tokens = []
    for entry in history:
        if not isinstance(entry, str):
            continue
        if entry.startswith(USER_PREFIX):
            body = entry[len(USER_PREFIX):]
            line_words = {w for w in words_of(body) if len(w) >= 3}
            if line_words & message_words:
                for found in names_of(body):
                    if found not in qualifying:
                        qualifying.append(found)
        elif entry.startswith(COMPANION_PREFIX):
            companion_tokens = words_of(entry[len(COMPANION_PREFIX):])

    mood = mood.strip().lower()
    reply = build_reply(name, MOOD_WORDS.get(mood, mood), qualifying, companion_tokens)
    result = {'reply': reply, 'remember': names_of(message)}
    with open(sys.argv[2], 'w', encoding='utf-8') as handle:
        handle.write(json.dumps(result) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
