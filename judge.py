"""裁判端，請勿放入選手工作區。"""
import json
import sys
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from office import Office
from floor import Floor


def race(fn, n=8):
    gate = Barrier(n, timeout=4)
    def run(i):
        gate.wait()
        return fn(i)
    with ThreadPoolExecutor(n) as pool:
        return list(pool.map(run, range(n)))


def trial(q, t):
    a, f = Office(), Floor()
    k = ['A', '工單7', 'X-99'][t]
    other = k + '0'
    if q == 'B001':
        for v in [[1, 2, 3], [8, 2, 5], [2, 11, 4]][t]:
            a.upload(k, 'c', v, str(v))
        a.upload(k, 'z', 99, 'z')
        return a.document(k, 'c', t != 0), ['3', '8', '11'][t]
    if q == 'B002':
        return a.submit(k, [[], ['x'], ['', 'y']][t]), ['draft', 'done', 'draft'][t]
    if q == 'B003':
        a.names = {'x': '登錄', 'y': ''}
        return a.label(['z', 'x', 'y'][t], k), [k, '登錄', k][t]
    if q == 'B004':
        a.machines = [(1, k, 'A'), (2, k, 'AB'), (3, other, 'A'), (4, k, 'A')]
        return a.devices(k, ['A', 'AB', 'a'][t]), [[1, 4], [2], []][t]
    if q == 'B005':
        a.rules = {k: False, other: True}
        return a.register([k, other, 'Z'][t]), [True, False, True][t]
    if q in ('S001', 'G003'):
        for i, c in enumerate([None, k, other, None, k]):
            a.upload('m', c, i, str(i))
        a.upload('n', k, 0, 'x')
        if q == 'S001':
            return a.attachments(['m', 'n', 'p'][t]), [list('01234'), ['x'], []][t]
        return a.attachments('m', [k, other, 'z'][t]), [['1', '4'], ['2'], []][t]
    if q == 'S002':
        return a.enough(*[(2,'kg',1200,'g'), (900,'mg',1,'g'), (0.3,'kg',300,'g')][t]), [True, False, True][t]
    if q == 'S003':
        a.checks[k] = ('QA', [k])
        a.freeze(k if t != 2 else other)
        a.checks[k][1].append('new')
        return a.inspection(k if t != 2 else other, bool(t)), ('QA', [k]) if t != 2 else ('STD', ['目視'])
    if q == 'S004':
        a.edit(k, [('a', 1), ('b', 2)])
        a.edit(other, [('a', 4)])
        a.edit(k, [('b', 3)])
        return [a.read(k, 'a'), a.read(k, 'b'), a.read(other, 'b')][t], [1, 3, None][t]
    if q == 'S005':
        a.codes = {'a':'X', 'b':k}
        return a.serial(['b','a','b'][t], [3,2.75,'4.00'][t], 5), [k+'-3x5','X-2.75x5',k+'-4.00x5'][t]
    if q == 'G002':
        a.publish(k, 1, ['old'])
        a.create('a', k)
        a.publish(k, 5, ['new'])
        if t == 2:
            a.publish(k, 3, ['late'])
        a.create('b', k)
        return a.orders['a' if t == 1 else 'b'], ['old' if t == 1 else 'new']
    if q == 'G004':
        a.purchase(k, '12/1', [None,'12/2',None][t])
        if t == 2:
            a.purchase(other, None, '12/3')
        return a.ready(k), t == 1
    if q == 'G005':
        a.definitions = [(k, 1, 'old'), (other, 4, 'b'), (k, 3, 'new')]
        if t == 1:
            a.definitions.reverse()
        if t == 2:
            a.definitions.append((other, 5, 'c'))
        return a.active(), {k:'new', other:'c' if t == 2 else 'b'}
    if q == 'G006':
        a.record(k, 1, 'a', 5)
        a.versions(k)
        a.record(k, 3, 'b', 8)
        a.record('Z'+k, 1, 'x', 2)
        return [a.versions(k), a.detail(k, 1), a.suggest(k)][t], [[1, 3], ('a', 5), [k]][t]
    if q == 'D001':
        f.update(k, 'a', 1)
        f.update(k, 'a', 2)
        f.update(k, 'b', 3)
        return f.progress(k, 'b' if t == 2 else 'a', t == 1), [2, 2, 3][t]
    if q == 'D002':
        race(lambda i: f.execute([k,other][i%2], 'a', i == 0))
        f.execute(k, 'a', False)
        f.execute(k, 'b', False)
        return [f.summary(k), f.summary(other), f.summary('z')][t], [(2,1), (1,0), (0,0)][t]
    if q == 'D003':
        if not t:
            return f.send(k, ['form']), False
        f.send(k, ['form','proof'])
        f.decide(k, 1, 'first', False)
        f.send(k, ['form','proof'])
        if t == 1:
            return (f.decide(k, 1, 'first', True), f.reviews[k]), (False, (2,'first',[]))
        wins = race(lambda i: f.decide(k, 2, 'first', True))
        f.decide(k, 2, 'second', True)
        return (sum(wins), f.reviews[k]), (1, (2, 'done', [True,True]))
    if q == 'D004':
        race(lambda i: f.post([k,other][i%2], '同名', i//2, i+1))
        if t:
            f.cancel(k, 0)
            f.cancel(k, 0)
        if t == 2:
            f.post(k, '同名', 1, 500)
        return (f.balance(k), f.balance(other)), ((15 if t else 16, [1,2,3] if t else [0,1,2,3]), (20,[0,1,2,3]))
    if q == 'D005':
        wins = race(lambda i: f.enroll(k, '同名'))
        f.enroll(other, '同名')
        if not t:
            return sum(wins), 1
        f.correct(k, 'a')
        f.correct(k, 'b')
        if t == 2:
            f.purge(k)
        return (f.dashboard(k), f.dashboard(other)), (None if t == 2 else ('b',2), ('同名',0))
    if q == 'K001':
        race(lambda i: f.count(k, i//2, 1, 'kg'))
        f.count(other, 0, 100, 'g')
        f.count(k, 4, 500, 'mg')
        book = [3800, 4100, 4000][t]
        return f.settle(k, book), (5,4000.5,[200.5,-99.5,0.5][t])
    if q == 'K002':
        wins = race(lambda i: f.print_doc('p', k))
        if not t:
            return sum(wins), 1
        if t == 1:
            return (f.print_doc('p', k, ' '), f.print_doc('q', k)), (False, True)
        for reason in 'abcd':
            f.print_doc('p', k, reason)
        return f.page('p', k, 2, 2), (5, [(3,'b'),(4,'c')])
    if q == 'K003':
        old = [('old', True)]
        f.change(k, 1, old)
        f.change(other, 1, [('x', True)])
        f.change(k, 2, [('y',True), ('z',False)])
        old.clear()
        while f.queue:
            f.deliver(-1 if t else 0)
        return f.view.get(other if t == 2 else k), ['x'] if t == 2 else ['y']
    if q == 'K004':
        wins = race(lambda i: f.advance(k, 1, 0, 'ok'))
        if not t:
            return (sum(wins), f.board(k)), (1, (1,1,[0]))
        if t == 1:
            f.advance(k, 1, 1, 'reject')
            f.advance(k, 1, 0, 'ok')
            for stage in range(4):
                f.advance(k, 2, stage, 'ok')
            return f.board(k), (2,4,[0,1,2,3])
        f.advance(k, 1, 1, 'void')
        return (f.advance(k, 1, -1, 'ok'), f.board(k)), (False, (1,-1,[0]))
    if q == 'K005':
        rows = {'a':3, 'b':5}
        race(lambda i: f.build(k, rows, 'Lin'))
        rows['a'] = 7
        if t:
            f.build(k, rows, 'Wu', True)
        if t == 2:
            return f.logs, [(k,'Lin'),(k,'Wu')]
        return f.preview(k, bool(t)), [({'a':7,'b':5},12)] if t else [({'a':3,'b':5},8)]
    raise KeyError(q)


def smoke():
    a, f = Office(), Floor()
    assert a.document('m','z') is None
    assert a.register('new') and not a.register('new')
    assert a.enough(1,'g',1,'g') and not a.enough(1,'g',2,'g')
    assert not a.ready('new')
    assert f.balance('new') == (0, [])
    assert f.board('new') == (1,0,[])
    assert not f.send('new', [])
    assert f.page('p','new',0,5) == (0, [])


if __name__ == '__main__':
    smoke()
    results = {}
    for q in sys.argv[2:]:
        results[q] = []
        for t in range(3):
            try:
                actual, expected = trial(q, t)
                results[q].append(bool(actual == expected))
            except Exception:
                traceback.print_exc(limit=2)
                results[q].append(False)
    print(json.dumps(results))

