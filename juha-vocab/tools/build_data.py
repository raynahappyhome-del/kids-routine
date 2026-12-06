#!/usr/bin/env python3
"""vocab-data.js 생성 — 두 교재·본문 Vocabulary·Glossary 단어를 한 파일로 묶는다.

원본: tools/words/base.json (기존 Ch.1·Ch.2) + tools/words/{five_voc,five_gloss,joey_voc,joey_gloss}.py
"""
import json, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)
sys.path.insert(0, os.path.join(BASE, 'words'))

import five_voc, joey_voc, five_gloss, joey_gloss
from en_defs import EN_DEF

POS_EN = {'n': '명사(noun)', 'v': '동사(verb)', 'adj': '형용사(adjective)',
          'adv': '부사(adverb)', 'phr': '표현(phrase)'}

base = json.load(open(os.path.join(BASE, 'words', 'base.json'), encoding='utf-8'))
base_words = {ch['id']: ch['words'] for ch in base['chapters']}

SRC = {}
for mod in (five_voc, joey_voc, five_gloss, joey_gloss):
    SRC.update(mod.VOC)

# dir 은 단원 id 로 정한다
DIRS = {
    'lsc1-ch1': 'assets/ch1', 'lsc1-ch2': 'assets/ch2',
    'lsc1-ch3': 'assets/ch3', 'lsc1-ch4': 'assets/ch4',
    'lsc1-ch5': 'assets/ch5', 'lsc1-ch6': 'assets/ch6',
    'lsc1-ch7': 'assets/ch7', 'lsc1-ch8': 'assets/ch8',
    'joey-ch1': 'assets/joey-ch1', 'joey-ch2': 'assets/joey-ch2',
    'joey-ch3': 'assets/joey-ch3', 'joey-ch4': 'assets/joey-ch4',
    'joey-ch5': 'assets/joey-ch5', 'joey-ch6': 'assets/joey-ch6',
    'joey-ep': 'assets/joey-ep',
}
for i in range(1, 7):
    DIRS['five-v%d' % i] = 'assets/five-v%d' % i
    DIRS['joey-v%d' % i] = 'assets/joey-v%d' % i

SHORTS = {'joey-ep': 'Epi.'}
for i in range(1, 9):
    SHORTS['lsc1-ch%d' % i] = 'Ch.%d' % i
for i in range(1, 7):
    SHORTS['joey-ch%d' % i] = 'Ch.%d' % i
    SHORTS['five-v%d' % i] = 'Voca %d' % i
    SHORTS['joey-v%d' % i] = 'Voca %d' % i


def chapter(cid):
    if cid in base_words:
        return {'id': cid, 'short': SHORTS[cid], 'label': 'Chapter %s' % cid.split('ch')[-1],
                'dir': DIRS[cid], 'words': base_words[cid]}
    meta = SRC[cid]
    words = []
    for n, t in enumerate(meta['words'], 1):
        en, past, pos, ko, hint, ex, scene = t[:7]
        star = bool(t[7]) if len(t) > 7 else False
        item = {'id': '%s-%d' % (cid, n), 'n': n, 'en': en, 'pos': POS_EN[pos],
                'ko': ko, 'past': past, 'hint': hint, 'ex': [ex], 'star': star,
                'scene': scene}
        if cid in EN_DEF:
            item['enDef'] = EN_DEF[cid][n - 1]
        words.append(item)
    return {'id': cid, 'short': SHORTS[cid], 'label': meta['label'], 'dir': DIRS[cid], 'words': words}


BOOKS = [
    {'id': 'five', 'name': 'Five Children and It', 'emoji': '📘', 'sections': [
        {'id': 'five-l1', 'kind': 'vocab', 'label': '본문 · Lesson 1',
         'chapters': ['five-v1', 'five-v2', 'five-v3']},
        {'id': 'five-l2', 'kind': 'vocab', 'label': '본문 · Lesson 2',
         'chapters': ['five-v4', 'five-v5', 'five-v6']},
        {'id': 'five-gl', 'kind': 'glossary', 'label': 'Glossary',
         'chapters': ['lsc1-ch%d' % i for i in range(1, 9)]},
    ]},
    {'id': 'joey', 'name': 'Joey and the Fire Hall Ghost', 'emoji': '👻', 'sections': [
        {'id': 'joey-l3', 'kind': 'vocab', 'label': '본문 · Lesson 3',
         'chapters': ['joey-v1', 'joey-v2', 'joey-v3']},
        {'id': 'joey-l4', 'kind': 'vocab', 'label': '본문 · Lesson 4',
         'chapters': ['joey-v4', 'joey-v5', 'joey-v6']},
        {'id': 'joey-gl', 'kind': 'glossary', 'label': 'Glossary',
         'chapters': ['joey-ch%d' % i for i in range(1, 7)] + ['joey-ep']},
    ]},
]

out_books = []
total = 0
for b in BOOKS:
    secs = []
    for s in b['sections']:
        chs = [chapter(c) for c in s['chapters']]
        total += sum(len(c['words']) for c in chs)
        secs.append({'id': s['id'], 'kind': s['kind'], 'label': s['label'], 'chapters': chs})
    out_books.append({'id': b['id'], 'name': b['name'], 'emoji': b['emoji'], 'sections': secs})

book = {'title': '영단어장', 'series': 'LSC 1', 'books': out_books}

js = ('/* 영단어장 단어 데이터 — tools/build_data.py 로 생성합니다. 직접 고치지 마세요.\n'
      '   books[].sections[].chapters[].words[]: {id, n, en, pos, ko, past, hint, ex:[영어 예문], star} */\n'
      'window.VOCAB_BOOK = ' + json.dumps(book, ensure_ascii=False, indent=1) + ';\n')
open(os.path.join(ROOT, 'data', 'vocab-data.js'), 'w', encoding='utf-8').write(js)

# index.html 의 데이터 스크립트 주소에 내용 해시를 붙여 캐시를 비껴가게 한다
import re, hashlib
ver = hashlib.sha1(js.encode('utf-8')).hexdigest()[:8]
idx_path = os.path.join(ROOT, 'index.html')
idx = open(idx_path, encoding='utf-8').read()
idx2 = re.sub(r'<script src="data/vocab-data\.js[^"]*"></script>',
              '<script src="data/vocab-data.js?v=%s"></script>' % ver, idx)
if idx2 != idx:
    open(idx_path, 'w', encoding='utf-8').write(idx2)
print('data version:', ver)

for b in out_books:
    print(b['name'], [(s['label'], sum(len(c['words']) for c in s['chapters'])) for s in b['sections']])
print('total words:', total)
