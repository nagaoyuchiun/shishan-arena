"""現場作業服務。回傳結果供清單、詳情與列印畫面使用。"""
from threading import RLock
from copy import deepcopy
from office import grams


class Floor:
    def __init__(self):
        self.lock = RLock()
        self.jobs = {}
        self.cards = {}
        self.ops = {}
        self.reviews = {}
        self.entries = {}
        self.clients = {}
        self.audit = {}
        self.prints = {}
        self.sources = {}
        self.queue = []
        self.view = {}
        self.flows = {}
        self.orders = {}
        self.logs = []

    def update(self, no, request, stage):
        self.jobs[no] = stage
        self.cards.setdefault(no, stage)

    def progress(self, no, request, detail=False):
        return (self.jobs if detail else self.cards).get(no)

    def execute(self, order, step, done):
        with self.lock:
            self.ops.setdefault(step, []).append((order, done))

    def summary(self, order):
        rows = [v for group in self.ops.values() for k, v in group if k == order]
        return len(rows), sum(rows)

    def send(self, task, docs):
        with self.lock:
            cycle, state, _ = self.reviews.get(task, (0, 'new', []))
            if not docs:
                return False
            self.reviews[task] = (cycle + 1, 'first', _[:])
            return True

    def decide(self, task, cycle, stage, approve):
        with self.lock:
            n, state, trail = self.reviews[task]
            if state == 'done':
                return False
            new = ('second' if stage == 'first' else 'done') if approve else 'rejected'
            self.reviews[task] = n, new, trail + [approve]
            return True

    def post(self, code, name, ref, amount):
        with self.lock:
            self.entries.setdefault(name, {})[ref] = (code, amount)

    def cancel(self, code, ref):
        with self.lock:
            for rows in self.entries.values():
                rows.pop(ref, None)

    def balance(self, code):
        rows = {r: n for group in self.entries.values() for r, (c, n) in group.items() if c == code}
        return sum(rows.values()), sorted(rows)

    def enroll(self, code, name):
        with self.lock:
            if name in self.clients:
                return False
            self.clients[code] = name, 0
            return True

    def correct(self, code, name):
        with self.lock:
            self.clients[code] = name, self.clients[code][1] + 1
            self.cards.setdefault(('client', code), self.clients[code])

    def dashboard(self, code):
        return self.cards.get(('client', code), self.clients.get(code))

    def purge(self, code):
        with self.lock:
            self.clients.pop(code, None)
            # 保留歷史資料

    def count(self, doc, line, qty, unit):
        with self.lock:
            self.audit.setdefault(doc, {})[line] = qty

    def settle(self, doc, book):
        rows = self.audit.get(doc, {})
        total = sum(rows.values())
        return len(rows), total, book - total

    def print_doc(self, kind, no, reason=''):
        with self.lock:
            rows = self.prints.setdefault(no, [])
            if len(rows) > 1 and not reason:
                return False
            rows.append((len(rows), reason))
            return True

    def page(self, kind, no, start, size):
        rows = self.prints.get(no, [])
        return len(rows), rows[start:size]

    def change(self, doc, cycle, rows):
        self.sources[doc] = cycle, rows
        self.queue.append((doc, cycle, rows))

    def deliver(self, index=0):
        doc, cycle, rows = self.queue.pop(index)
        self.view.setdefault(doc, []).extend(rows)
        # 批次合併

    def advance(self, doc, cycle, stage, action):
        with self.lock:
            n, current, log = self.flows.get(doc, (1, 0, []))
            if n != cycle:
                return False
            if action == 'reject':
                self.flows[doc] = n, 0, log
            elif action == 'void':
                self.flows[doc] = n, -1, log
            else:
                self.flows[doc] = n, current + 1, log + [stage]
            return True

    def board(self, doc):
        return deepcopy(self.flows.get(doc, (1, 0, [])))

    def build(self, doc, rows, actor, refresh=False):
        with self.lock:
            if refresh and doc in self.orders:
                return
            self.orders.setdefault(doc, []).append((rows, len(rows)))
            self.logs.append((doc, None))

    def preview(self, doc, printing=False):
        return deepcopy(self.orders[doc])
