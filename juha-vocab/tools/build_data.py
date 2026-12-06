#!/usr/bin/env python3
"""vocab-data.js 생성 — 원본 카드 HTML에서 단어를 읽어 영어 예문·품사 영문을 붙인다."""
import json, io, os

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)

POS_EN = {'명사': '명사(noun)', '동사': '동사(verb)', '형용사': '형용사(adjective)', '부사': '부사(adverb)', '구': '표현(phrase)', '표현': '표현(phrase)'}

EX = {
 ('lsc1-ch1', 1): ["He made a face at the funny smell.", "She can make a face like a monkey."],
 ('lsc1-ch1', 2): ["The bus went up a winding road.", "We walked along a winding path."],
 ('lsc1-ch1', 3): ["The car stopped on the gravel.", "I heard gravel under my shoes."],
 ('lsc1-ch1', 4): ["The cow sleeps in the red barn.", "We saw a big barn on the farm."],
 ('lsc1-ch1', 5): ["He learns woodwork from his grandpa.", "Her woodwork bird is very cute."],
 ('lsc1-ch1', 6): ["Mom opened the shutter to let in the sun.", "The old shutter is stuck."],
 ('lsc1-ch1', 7): ["I left my shoes on the porch.", "Grandma waved from the porch."],
 ('lsc1-ch1', 8): ["She looked dreamily at the clouds.", "He smiled dreamily and said nothing."],
 ('lsc1-ch1', 9): ["My suitcase is full of clothes.", "Dad put the suitcase in the car."],
 ('lsc1-ch1', 10): ["The skyscraper is taller than the clouds.", "We took a photo of a glass skyscraper."],
 ('lsc1-ch1', 11): ["I organize my books every Sunday.", "She organized her desk before class."],
 ('lsc1-ch1', 12): ["The fly kept bothering me.", "Don't bother your sister while she reads."],
 ('lsc1-ch1', 13): ["I can rely on my best friend.", "The baby relies on her mom."],
 ('lsc1-ch1', 14): ["The clown entertained the children.", "He can entertain us with magic tricks."],
 ('lsc1-ch1', 15): ["The big boy sneered at my drawing.", "Don't sneer at other people's work."],
 ('lsc1-ch1', 16): ["He unbuckled his seat belt.", "I can unbuckle my shoes by myself."],
 ('lsc1-ch1', 17): ["The girls chattered all the way home.", "The monkeys chattered in the tree."],
 ('lsc1-ch1', 18): ["The dry leaves rustled under my feet.", "I heard the paper rustle in the box."],
 ('lsc1-ch1', 19): ["A pink wildflower grew by the path.", "We picked wildflowers in the field."],
 ('lsc1-ch1', 20): ["That watermelon is enormous!", "The elephant has enormous ears."],
 ('lsc1-ch2', 1): ["The singer wanted fame and love.", "The movie brought him fame."],
 ('lsc1-ch2', 2): ["My grandpa has a wrinkled face.", "This shirt is wrinkled."],
 ('lsc1-ch2', 3): ["This house is as old as the school.", "The tree is as old as my grandma."],
 ('lsc1-ch2', 4): ["The Ichthyosaurus swam in the ancient sea.", "The Ichthyosaurus had four flippers."],
 ('lsc1-ch2', 5): ["She flipped her hair back.", "He flipped the pancake in the pan."],
 ('lsc1-ch2', 6): ["Can you blow up this balloon?", "The balloon blew up too big."],
 ('lsc1-ch2', 7): ["The rabbit burrowed into the ground.", "Moles burrow under the ground."],
 ('lsc1-ch2', 8): ["The sunset turned the sea orange.", "We watched the sunset from the hill."],
 ('lsc1-ch2', 9): ["I recognize you from school!", "She recognized her friend in the crowd."],
 ('lsc1-ch2', 10): ["I suggest we walk to the park.", "He suggested a new game."],
 ('lsc1-ch2', 11): ["I refuse to eat broccoli.", "She refused to go to bed."],
 ('lsc1-ch2', 12): ["He convinced me to join the club.", "I will convince Dad to buy it."],
 ('lsc1-ch2', 13): ["We were late because of a traffic jam.", "A traffic jam made the road very slow."],
 ('lsc1-ch2', 14): ["The cat spied on the little bird.", "Don't spy on your brother."],
 ('lsc1-ch2', 15): ["The camera flashed in my eyes.", "Lightning flashed across the sky."],
 ('lsc1-ch2', 16): ["This is my personal diary.", "Everyone has personal things."],
 ('lsc1-ch2', 17): ["The kids huddled under one blanket.", "We huddled together in the cold."],
 ('lsc1-ch2', 18): ["Please mind your own business.", "He minds his own business at school."],
 ('lsc1-ch2', 19): ["The children climbed on the haystack.", "A pitchfork stood by the haystack."],
 ('lsc1-ch2', 20): ["That garden is private property.", "We must not enter private property."],
 ('lsc1-ch2', 21): ["The poor dog was starving.", "Don't starve yourself; eat lunch."],
}

STAR_DEFAULT = {('lsc1-ch1', 13), ('lsc1-ch2', 12)}

src = json.load(open(os.path.join(BASE, 'source-words.json'), encoding='utf-8'))

chapters = [
    {'id': 'lsc1-ch1', 'short': 'Ch.1', 'label': 'Chapter 1', 'dir': 'assets/ch1'},
    {'id': 'lsc1-ch2', 'short': 'Ch.2', 'label': 'Chapter 2', 'dir': 'assets/ch2'},
]

out_chapters = []
seen = 0
for meta in chapters:
    words = []
    for w in src[meta['id']]:
        key = (meta['id'], w['n'])
        ex = EX[key]
        assert len(ex) == 2, key
        pos_full = POS_EN[w['pos']]
        words.append({
            'id': '%s-%d' % (meta['id'], w['n']),
            'n': w['n'],
            'en': w['en'],
            'pos': pos_full,
            'ko': w['ko'],
            'past': w['past'],
            'hint': w['hint'],
            'ex': [ex[0]],
            'star': key in STAR_DEFAULT,
        })
        seen += 1
    out_chapters.append({
        'id': meta['id'],
        'short': meta['short'],
        'label': meta['label'],
        'dir': meta['dir'],
        'words': words,
    })

book = {
    'book': 'Five Children and It',
    'series': 'LSC1',
    'title': '영단어장',
    'chapters': out_chapters,
}

js = '/* 영단어장 단어 데이터 — 새 단원은 chapters 배열에 객체 하나만 추가하면 앱에 자동으로 나옵니다.\n' \
     '   단어 객체: {id, n, en, pos, ko, past, hint, ex:[영어 예문], star} */\n' \
     'window.VOCAB_BOOK = ' + json.dumps(book, ensure_ascii=False, indent=2) + ';\n'

open(os.path.join(ROOT, 'data', 'vocab-data.js'), 'w', encoding='utf-8').write(js)
print('chapters:', len(out_chapters), 'words:', seen)
