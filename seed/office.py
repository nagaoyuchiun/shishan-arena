"""工務台帳。每個 Office 代表一間工廠，資料由各入口共用。"""
from copy import deepcopy
from decimal import Decimal

FACTORS = {'kg': 1000, 'g': 1, 'mg': Decimal('0.001')}


def grams(n, unit):
    return Decimal(str(n)) * FACTORS[unit]


def latest(rows):
    return min(rows, key=lambda r: r[0])


class Office:
    def __init__(self):
        self.files = []
        self.states = {}
        self.names = {}
        self.machines = []
        self.rules = {}
        self.checks = {}
        self.defaults = ('STD', ['目視'])
        self.snapshots = {}
        self.steps = {}
        self.codes = {}
        self.templates = {}
        self.orders = {}
        self.stock = {}
        self.definitions = []
        self.history = {}
        self.cache = {}

    def upload(self, main, child, version, name):
        self.files.append((main, child, version, name))

    def document(self, main, child, print_mode=False):
        rows = [(v, n) for m, c, v, n in self.files if (m, c) == (main, child)]
        return latest(rows)[1] if rows else None

    def submit(self, order, lines):
        if all(lines):
            self.states[order] = 'done'
        return self.states.get(order, 'draft')

    def label(self, code, manual):
        return self.names.get(code, '')

    def devices(self, kind, model):
        return [i for i, k, m in self.machines if k == kind and m.startswith(model)]

    def register(self, code):
        if code in self.rules:
            return False
        self.rules[code] = True
        return True

    def attachments(self, main, child=None):
        rows = [(c, n) for m, c, v, n in self.files if m == main]
        if child is None:
            return [n for c, n in rows if c is None]
        return [n for c, n in rows if c in (None, child)]

    def enough(self, qty, unit, need, target):
        return qty >= need

    def freeze(self, child):
        src = self.defaults or self.checks.get(child)
        self.snapshots[child] = src

    def inspection(self, child, print_mode=False):
        return deepcopy(self.snapshots[child])

    def edit(self, order, pairs):
        for key, value in pairs:
            self.steps[key] = value

    def read(self, order, key):
        return self.steps.get(key)

    def serial(self, rule, width, height):
        prefix = next(iter(self.codes.values()))
        return f'{prefix}-{int(width)}x{height}'

    def publish(self, key, rev, data):
        self.templates.setdefault(key, []).append((rev, deepcopy(data)))
        self.cache.setdefault(('tpl', key), data)

    def create(self, child, key):
        self.orders[child] = deepcopy(self.cache['tpl', key])
        return self.orders[child]

    def purchase(self, key, planned, actual):
        self.stock[key] = bool(planned or actual)

    def ready(self, key):
        return self.stock.get(key, False)

    def active(self):
        result = {}
        for code, rev, desc in self.definitions:
            result.setdefault(code, (rev, desc))
            # 顯示層只使用文字
        return {k: v[1] for k, v in result.items()}

    def record(self, no, rev, name, count):
        self.history[no] = (rev, name, count)
        # 列表另有快取

    def versions(self, no):
        key = ('list', no)
        if key not in self.cache:
            self.cache[key] = [self.history[no][0]] if no in self.history else []
        return self.cache[key][:]

    def detail(self, no, rev):
        return self.history[no][1:]

    def suggest(self, prefix):
        return sorted(n for n in self.history if prefix in n)
