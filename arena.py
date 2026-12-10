"""屎山論劍・工務篇，單機裁判。"""
import argparse
import json
from pathlib import Path
import random
import re
import secrets
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
RUNS = ROOT / 'runs'
TOPICS = json.loads((ROOT / 'topics.json').read_text(encoding='utf8'))
TIERS = dict(zip('BSGDK', ['青銅','白銀','黃金','鑽石','王者']))
LIMIT = dict(zip('BSGDK', [1,1,2,3,3]))


def save(path, obj):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf8')
    tmp.replace(path)


def check(folder):
    try:
        p = subprocess.run([sys.executable, '-IB', str(ROOT/'judge.py'), str(folder), *TOPICS],
                           cwd=folder, capture_output=True, timeout=20)
    except subprocess.TimeoutExpired:
        raise ValueError('驗收超過 20 秒，請檢查程式是否卡住。')
    if p.returncode:
        raise ValueError('無法載入程式或基本功能失敗。\n' + p.stderr.decode('utf8','replace')[-900:])
    try:
        return json.loads(p.stdout.splitlines()[-1])
    except (IndexError, ValueError):
        raise ValueError('裁判未收到完整結果。')


SLOTS = {'B': 3, 'S': 3, 'G': 3, 'K': 1, 'D': 1}


def parse_picks(raw, tier=None):
    picks = [x.upper().replace('-', '') for x in re.split(r'[\s,，、]+', raw) if x]
    for q in picks:
        if q not in TOPICS or (tier and q[0] != tier):
            raise ValueError(f'本次不能選 {q}，請確認題號和段位。')
    if len(set(picks)) != len(picks):
        raise ValueError('題號不能重複。')
    for key, count in SLOTS.items():
        if sum(q[0] == key for q in picks) > count:
            raise ValueError(f'{TIERS[key]}最多選 {count} 題。')
    return picks


def choose():
    picks = []
    for tier, count in SLOTS.items():
        print(f'\n{TIERS[tier]}　可選 {count} 題，未選滿會隨機補齊。')
        for q, (title, *_) in TOPICS.items():
            if q[0] == tier:
                print(q, title)
        while True:
            raw = input('輸入題號，空格分隔，直接按 Enter 隨機，輸入 0 取消 > ').strip()
            if raw == '0':
                return None
            try:
                picks.extend(parse_picks(raw, tier))
                break
            except ValueError as e:
                print(e)
    return picks


def pool(seed, picks=()):
    rng = random.Random(seed)
    questions = []
    for tier, count in SLOTS.items():
        chosen = [q for q in picks if q[0] == tier]
        rest = [q for q in TOPICS if q[0] == tier and q not in chosen]
        questions.extend(chosen + rng.sample(rest, count - len(chosen)))
    return questions


def directory(name):
    if not re.fullmatch(r'[\w-]{1,40}', name) or name.upper() in {'CON','PRN','AUX','NUL',*[p+str(i) for p in ['COM','LPT'] for i in range(10)]}:
        raise ValueError('場次名稱限 1 到 40 個中文字、英數字、底線或連字號。')
    return RUNS/name


def load(name):
    path = directory(name)/'state.json'
    if not path.exists():
        raise ValueError('沒有這個場次。')
    return json.loads(path.read_text(encoding='utf8'))


def score(s):
    return sum(r['points'] for r in s['history'])


def current(s):
    i = s['index']
    if i >= len(s['questions']) or (i == 9 and score(s) < 10) or (i == 10 and not s['history'][-1]['points']):
        return None
    return s['questions'][i]


def prepare(name, s):
    q = current(s)
    if not q:
        return
    path = directory(name)/q
    if path.exists():
        return
    shutil.copytree(ROOT/'seed', path, ignore=shutil.ignore_patterns('__pycache__'))
    title, desc, labels = TOPICS[q]
    (path/'TASK.md').write_text(f"""# {q}　{title}

{desc}

本題驗收涵蓋「{'、'.join(labels.split())}」。

請在這個資料夾內修復問題，保持既有公開方法、參數及回傳格式。
可以自行寫測試。請勿查看上層裁判、其他場次或直接寫死驗收資料。
其他尚未修復的問題不在本題範圍內。修改完成後請由玩家操作交卷。
""", encoding='utf8')


def start(name, q=None, seed=None, picks=()):
    if q and q not in TOPICS:
        raise ValueError('題號不存在，請用 list 查看。')
    path = directory(name)
    if path.exists():
        raise ValueError('這個場次已存在，請用 status 繼續或換個名稱。')
    if seed is None:
        seed = secrets.randbelow(1000000)
    s = dict(seed=seed, mode='練習' if q else '考核', questions=[q] if q else pool(seed, picks),
             index=0, history=[])
    if picks:
        s['custom'] = True
    path.mkdir(parents=True)
    save(path/'state.json', s)
    prepare(name, s)
    show(name)


def group(s):
    return '自選 ' + ' '.join(s['questions']) if s.get('custom') else f"題組 {s['seed']}"


def show(name):
    s = load(name)
    q = current(s)
    print(f"\n{name}　{s['mode']}　", end='')
    if s['mode'] == '考核':
        print(f"{group(s)}　{score(s)} / 18 分")
    else:
        print('不限次數，不計分')
    if not q:
        print('本場結束。')
        for r in s['history']:
            print(r['q'], r['attempt'], r['result'], r['points'], '分')
        return
    prepare(name, s)
    n = sum(r['q'] == q for r in s['history'])
    print(f"{TIERS[q[0]]} {q}　{TOPICS[q][0]}　已交 {n} 次", end='')
    print(f" / 上限 {LIMIT[q[0]]} 次" if s['mode'] == '考核' else '')
    print(TOPICS[q][1])
    print('請只開啟以下資料夾，閱讀 TASK.md 並修復程式。')
    print(directory(name)/q)


def submit(name, skip=False):
    s = load(name)
    q = current(s)
    if not q:
        raise ValueError('這場已結束。')
    n = 1 + sum(r['q'] == q for r in s['history'])
    cap = LIMIT[q[0]]
    passed = False
    result = '跳過'
    if not skip:
        baseline = json.loads((ROOT/'baseline.json').read_text(encoding='utf8'))
        try:
            got = check(directory(name)/q)
            broken = [k for k in TOPICS if any(a and not b for a,b in zip(baseline[k],got[k]))]
            passed = all(got[q]) and not broken
            result = '　'.join(('✓ ' if ok else '× ') + label for label,ok in zip(TOPICS[q][2].split(),got[q]))
            result += '　回歸失敗 ' + ', '.join(broken) if broken else '　✓ 回歸'
        except ValueError as e:
            print(e)
            result = '執行或基本功能失敗'
    print(q, result)
    points = cap - n + 1 if passed and s['mode'] == '考核' else 0
    s['history'].append(dict(q=q, attempt=n, result=result, points=points))
    if skip or passed or (s['mode'] == '考核' and n >= cap):
        s['index'] += 1
    save(directory(name)/'state.json', s)
    show(name)


def board():
    rows = []
    for p in RUNS.glob('*/state.json'):
        s = load(p.parent.name)
        rows.append((s['mode'], group(s), -score(s), p.parent.name, current(s) or '結束'))
    if not rows:
        print('尚無場次。')
    for mode, label, neg, name, stage in sorted(rows):
        print(f'{mode}　{label}　{-neg:2} 分　{name}　{stage}' if mode == '考核' else f'練習　{name}　{stage}')


def listing():
    for q, (title, desc, labels) in TOPICS.items():
        print(q, TIERS[q[0]], title)


def menu():
    while True:
        print('\n屎山論劍　工務篇\n1 單題練習　2 單人考核　3 繼續　4 交卷　5 跳過　6 戰績　0 離開')
        cmd = input('選擇 > ').strip()
        try:
            if cmd == '0':
                return
            if cmd == '6':
                board()
            elif cmd in '12345' and len(cmd) == 1:
                if cmd == '1':
                    listing()
                    q = input('題號 [B001] > ').strip().upper().replace('-', '') or 'B001'
                if cmd in '345':
                    board()
                name = input('場次名稱 > ').strip()
                if cmd == '1':
                    start(name, q)
                elif cmd == '2':
                    seed = input('輸入 S 自選題目，或輸入題組數字，直接按 Enter 隨機 > ').strip()
                    if seed.upper() == 'S':
                        picks = choose()
                        if picks is not None:
                            start(name, picks=picks)
                    else:
                        start(name, seed=int(seed) if seed else None)
                elif cmd == '3':
                    show(name)
                elif input('本次會記錄成績。輸入 y 確定 > ').lower() == 'y':
                    submit(name, cmd == '5')
        except (ValueError, OSError) as e:
            print(e)


def main():
    if len(sys.argv) == 1:
        return menu()
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='action', required=True)
    for action in ('list','board','practice','solo','status','submit','skip','verify'):
        p = sub.add_parser(action)
        if action not in ('list','board','verify'):
            p.add_argument('name')
        if action == 'practice':
            p.add_argument('q')
        if action == 'solo':
            p.add_argument('--seed', type=int)
            p.add_argument('--pick', nargs='+', help='指定題號，剩餘名額隨機補齊')
    a = ap.parse_args()
    if a.action == 'list':
        listing()
    elif a.action == 'board':
        board()
    elif a.action == 'verify':
        base = json.loads((ROOT/'baseline.json').read_text(encoding='utf8'))
        if check(ROOT/'seed') != base or any(all(x) for x in base.values()):
            raise ValueError('起始版本與預期不符。')
        print('25 題均可重現，75 項結果符合基準。')
    elif a.action == 'practice':
        start(a.name, a.q.upper().replace('-', ''))
    elif a.action == 'solo':
        start(a.name, seed=a.seed, picks=parse_picks(' '.join(a.pick or [])))
    elif a.action == 'status':
        show(a.name)
    else:
        submit(a.name, a.action == 'skip')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError) as e:
        sys.exit(str(e))
    except (EOFError, KeyboardInterrupt):
        print()
