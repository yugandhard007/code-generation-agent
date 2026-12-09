"""Reference solutions, used only to prove each hidden test suite is correct."""

REFERENCE = {}

REFERENCE["binary_search"] = '''
def binary_search(arr, target):
    lo, hi = 0, len(arr)
    while lo < hi:
        mid = (lo + hi) // 2
        if arr[mid] < target: lo = mid + 1
        else: hi = mid
    return lo if lo < len(arr) and arr[lo] == target else -1
'''

REFERENCE["roman_to_int"] = '''
V = {"I":1,"V":5,"X":10,"L":50,"C":100,"D":500,"M":1000}
def roman_to_int(s):
    s = s.upper()
    if not s or any(c not in V for c in s): raise ValueError(s)
    total = 0
    for i, c in enumerate(s):
        v = V[c]
        total += -v if i + 1 < len(s) and V[s[i+1]] > v else v
    return total
'''

REFERENCE["lru_cache"] = '''
from collections import OrderedDict
class LRUCache:
    def __init__(self, capacity):
        self.cap, self.d = capacity, OrderedDict()
    def get(self, key):
        if key not in self.d: return -1
        self.d.move_to_end(key); return self.d[key]
    def put(self, key, value):
        if self.cap <= 0: return
        self.d[key] = value; self.d.move_to_end(key)
        if len(self.d) > self.cap: self.d.popitem(last=False)
'''

REFERENCE["merge_intervals"] = '''
def merge_intervals(intervals):
    out = []
    for s, e in sorted(intervals, key=lambda x: x[0]):
        if out and s <= out[-1][1]: out[-1][1] = max(out[-1][1], e)
        else: out.append([s, e])
    return out
'''

REFERENCE["word_freq"] = '''
import re
from collections import Counter
def top_words(text, n):
    c = Counter(re.findall(r"[a-z']+", text.lower()))
    return sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[:n]
'''

REFERENCE["valid_parens"] = '''
def is_balanced(s):
    pairs, st = {")":"(", "]":"[", "}":"{"}, []
    for c in s:
        if c in "([{": st.append(c)
        elif c in pairs:
            if not st or st.pop() != pairs[c]: return False
    return not st
'''

REFERENCE["flatten"] = '''
def flatten(obj):
    out, stack = [], [iter([obj])]
    while stack:
        for x in stack[-1]:
            if isinstance(x, (list, tuple)):
                stack.append(iter(x)); break
            out.append(x)
        else:
            stack.pop()
    return out
'''

REFERENCE["parse_duration"] = '''
import re
_P = re.compile(r"^(?:(\\d+)h)?\\s*(?:(\\d+)m)?\\s*(?:(\\d+)s)?$")
def parse_duration(s):
    s = s.strip()
    m = _P.match(s)
    if not s or not m or not any(m.groups()): raise ValueError(s)
    h, mi, se = (int(g) if g else 0 for g in m.groups())
    return h * 3600 + mi * 60 + se
'''

REFERENCE["rle"] = '''
import re
from itertools import groupby
def rle_encode(s):
    return "".join(f"{len(list(g))}{k}" for k, g in groupby(s))
def rle_decode(s):
    return "".join(ch * int(n) for n, ch in re.findall(r"(\\d+)(\\D)", s))
'''

REFERENCE["matrix_spiral"] = '''
def spiral(matrix):
    m = [list(r) for r in matrix if r]
    out = []
    while m:
        out += m.pop(0)
        m = [list(r) for r in zip(*m)][::-1]
    return out
'''

REFERENCE["csv_line"] = '''
def parse_csv_line(line):
    fields, cur, i, q = [], [], 0, False
    while i < len(line):
        c = line[i]
        if q:
            if c == '"':
                if i + 1 < len(line) and line[i+1] == '"': cur.append('"'); i += 1
                else: q = False
            else: cur.append(c)
        elif c == '"': q = True
        elif c == ",": fields.append("".join(cur)); cur = []
        else: cur.append(c)
        i += 1
    fields.append("".join(cur))
    return fields
'''

REFERENCE["primes"] = '''
def primes_up_to(n):
    if n < 2: return []
    s = bytearray([1]) * (n + 1); s[0] = s[1] = 0
    for i in range(2, int(n ** 0.5) + 1):
        if s[i]: s[i*i::i] = bytearray(len(s[i*i::i]))
    return [i for i, v in enumerate(s) if v]
'''

REFERENCE["anagram_groups"] = '''
def group_anagrams(words):
    g = {}
    for w in words: g.setdefault("".join(sorted(w)), []).append(w)
    return list(g.values())
'''

REFERENCE["semver"] = '''
def _pre_key(p):
    return [(0, int(x), "") if x.isdigit() else (1, 0, x) for x in p.split(".")]
def compare_versions(a, b):
    def split(v):
        core, _, pre = v.partition("-")
        return tuple(int(x) for x in core.split(".")), pre
    (ca, pa), (cb, pb) = split(a), split(b)
    if ca != cb: return -1 if ca < cb else 1
    if pa == pb: return 0
    if not pa: return 1
    if not pb: return -1
    ka, kb = _pre_key(pa), _pre_key(pb)
    return -1 if ka < kb else 1
'''

REFERENCE["moving_average"] = '''
def moving_average(values, window):
    if not isinstance(window, int) or window <= 0: raise ValueError(window)
    if window > len(values): return []
    s = sum(values[:window]); out = [s / window]
    for i in range(window, len(values)):
        s += values[i] - values[i - window]; out.append(s / window)
    return out
'''

REFERENCE["deep_merge"] = '''
import copy
def deep_merge(a, b):
    out = copy.deepcopy(a)
    for k, v in b.items():
        if isinstance(out.get(k), dict) and isinstance(v, dict): out[k] = deep_merge(out[k], v)
        else: out[k] = copy.deepcopy(v)
    return out
'''

REFERENCE["bank_account"] = '''
class InsufficientFunds(Exception):
    pass
class BankAccount:
    def __init__(self, owner, balance=0):
        self.owner, self._balance, self.history = owner, balance, []
    @property
    def balance(self): return self._balance
    @staticmethod
    def _check(a):
        if not isinstance(a, (int, float)) or a <= 0: raise ValueError(a)
    def deposit(self, amount):
        self._check(amount); self._balance += amount; self.history.append(("deposit", amount))
    def withdraw(self, amount):
        self._check(amount)
        if amount > self._balance: raise InsufficientFunds(amount)
        self._balance -= amount; self.history.append(("withdraw", amount))
'''

REFERENCE["topo_sort"] = '''
import heapq
def topo_sort(deps):
    nodes = set(deps) | {d for ds in deps.values() for d in ds}
    indeg = {n: 0 for n in nodes}; users = {n: [] for n in nodes}
    for t, ds in deps.items():
        for d in set(ds): indeg[t] += 1; users[d].append(t)
    ready = [n for n in nodes if indeg[n] == 0]; heapq.heapify(ready); out = []
    while ready:
        n = heapq.heappop(ready); out.append(n)
        for u in users[n]:
            indeg[u] -= 1
            if indeg[u] == 0: heapq.heappush(ready, u)
    if len(out) != len(nodes): raise ValueError("cycle")
    return out
'''

REFERENCE["int_to_words"] = '''
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
def _lt1000(n):
    parts = []
    if n >= 100: parts.append(ONES[n // 100] + " hundred"); n %= 100
    if n >= 20: parts.append(TENS[n // 10] + ("-" + ONES[n % 10] if n % 10 else ""))
    elif n: parts.append(ONES[n])
    return " ".join(parts)
def number_to_words(n):
    if not 0 <= n <= 999999: raise ValueError(n)
    if n == 0: return "zero"
    th, rest = divmod(n, 1000)
    return " ".join(p for p in [(_lt1000(th) + " thousand") if th else "", _lt1000(rest)] if p)
'''

REFERENCE["rate_limiter"] = '''
import time
class TokenBucket:
    def __init__(self, capacity, refill_per_sec, clock=time.monotonic):
        self.cap, self.rate, self.clock = capacity, refill_per_sec, clock
        self.tokens, self.t = float(capacity), clock()
    def allow(self, cost=1):
        now = self.clock()
        self.tokens = min(self.cap, self.tokens + (now - self.t) * self.rate); self.t = now
        if cost <= self.tokens: self.tokens -= cost; return True
        return False
'''

REFERENCE["json_path"] = '''
import re
_TOK = re.compile(r"([^.\\[\\]]+)|\\[(-?\\d+)\\]")
def get_path(data, path, default=None):
    cur = data
    for key, idx in _TOK.findall(path):
        if key:
            if not isinstance(cur, dict) or key not in cur: return default
            cur = cur[key]
        else:
            i = int(idx)
            if not isinstance(cur, list) or i < 0 or i >= len(cur): return default
            cur = cur[i]
    return cur
'''

REFERENCE["calc"] = '''
import re
def evaluate(expr):
    toks = re.findall(r"\\d+\\.?\\d*|\\.\\d+|[-+*/()]|\\S", expr)
    pos = 0
    def peek(): return toks[pos] if pos < len(toks) else None
    def take():
        nonlocal pos; t = peek(); pos += 1; return t
    def expr_():
        v = term()
        while peek() in ("+", "-"):
            v = v + term() if take() == "+" else v - term()
        return v
    def term():
        v = factor()
        while peek() in ("*", "/"):
            if take() == "*": v *= factor()
            else: v /= factor()
        return v
    def factor():
        t = take()
        if t == "-": return -factor()
        if t == "(":
            v = expr_()
            if take() != ")": raise ValueError("missing )")
            return v
        if t is not None and re.fullmatch(r"\\d+\\.?\\d*|\\.\\d+", t): return float(t)
        raise ValueError(f"unexpected {t!r}")
    v = expr_()
    if pos != len(toks): raise ValueError("trailing input")
    return v
'''

REFERENCE["chunk_text"] = '''
def chunk_text(text, max_chars, overlap):
    words, chunks, cur = text.split(), [], []
    fresh = 0  # words in cur that are not overlap
    def size(ws): return len(" ".join(ws))
    for w in words:
        if cur and size(cur + [w]) > max_chars:
            if fresh: chunks.append(" ".join(cur))
            tail = []
            for x in reversed(cur):
                if size([x] + tail) <= overlap: tail.insert(0, x)
                else: break
            cur = tail if tail and size(tail + [w]) <= max_chars else []
            fresh = 0
        cur.append(w); fresh += 1
    if fresh: chunks.append(" ".join(cur))
    return chunks
'''
