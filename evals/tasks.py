"""Benchmark tasks with hidden tests.

Each task is a plain-English spec, the way a developer would type it. The agent
never sees ``hidden_tests``; they are only used to score the final code.
Specs are written to contain the kind of detail a quick first draft misses
(edge cases, exact return types, tie-breaking rules). A reference solution for
every task lives in ``reference.py`` and ``tests/test_eval_tasks.py`` checks that
each reference passes its hidden tests, so the tests themselves are verified.
"""

TASKS = [
    dict(id="binary_search", category="algorithms",
         task="Write a function `binary_search(arr, target)` that returns the index of `target` in the sorted list `arr`, or -1 if it is absent. If `target` appears more than once, return the index of its first occurrence. Must run in O(log n).",
         hidden_tests='''
from solution import binary_search
def test_basic(): assert binary_search([1,3,5,7], 5) == 2
def test_absent(): assert binary_search([1,3,5,7], 4) == -1
def test_empty(): assert binary_search([], 1) == -1
def test_first_dup(): assert binary_search([1,2,2,2,2,3], 2) == 1
def test_all_same(): assert binary_search([4]*50, 4) == 0
def test_ends(): assert binary_search([1,2,3], 1) == 0 and binary_search([1,2,3], 3) == 2
'''),
    dict(id="roman_to_int", category="parsing",
         task="Write `roman_to_int(s)` converting a Roman numeral string (I, V, X, L, C, D, M, with subtractive forms like IV and CM) to an int. Accept lowercase too. Raise ValueError for an empty string or any character that is not a Roman numeral letter.",
         hidden_tests='''
from solution import roman_to_int
def test_simple(): assert roman_to_int("III") == 3
def test_sub(): assert roman_to_int("MCMXCIV") == 1994
def test_lower(): assert roman_to_int("xlii") == 42
def test_empty():
    try: roman_to_int(""); assert False
    except ValueError: pass
def test_bad_char():
    try: roman_to_int("XIZ"); assert False
    except ValueError: pass
'''),
    dict(id="lru_cache", category="data-structures",
         task="Implement a class `LRUCache(capacity)` with `get(key)` returning the value or -1 if missing, and `put(key, value)`. When the cache is full, `put` of a new key evicts the least recently used key. Both `get` and `put` of an existing key count as a use. Capacity 0 means nothing is ever stored. O(1) per operation.",
         hidden_tests='''
from solution import LRUCache
def test_basic():
    c = LRUCache(2); c.put(1, 1); c.put(2, 2)
    assert c.get(1) == 1; c.put(3, 3); assert c.get(2) == -1; assert c.get(3) == 3
def test_update_refreshes():
    c = LRUCache(2); c.put(1, 1); c.put(2, 2); c.put(1, 10); c.put(3, 3)
    assert c.get(1) == 10 and c.get(2) == -1
def test_zero():
    c = LRUCache(0); c.put(1, 1); assert c.get(1) == -1
def test_get_refreshes():
    c = LRUCache(2); c.put(1, 1); c.put(2, 2); c.get(1); c.put(3, 3)
    assert c.get(2) == -1 and c.get(1) == 1
'''),
    dict(id="merge_intervals", category="algorithms",
         task="Write `merge_intervals(intervals)` that takes a list of [start, end] pairs (any order) and returns a new list of merged, non-overlapping intervals sorted by start. Intervals that touch, like [1, 3] and [3, 5], must be merged. Do not modify the input list.",
         hidden_tests='''
from solution import merge_intervals
def norm(x): return [list(i) for i in x]
def test_basic(): assert norm(merge_intervals([[1,3],[2,6],[8,10],[15,18]])) == [[1,6],[8,10],[15,18]]
def test_touch(): assert norm(merge_intervals([[1,3],[3,5]])) == [[1,5]]
def test_unsorted(): assert norm(merge_intervals([[5,6],[1,2]])) == [[1,2],[5,6]]
def test_contained(): assert norm(merge_intervals([[1,10],[2,3]])) == [[1,10]]
def test_empty(): assert merge_intervals([]) == []
def test_no_mutation():
    x = [[3,4],[1,2]]; merge_intervals(x); assert x == [[3,4],[1,2]]
'''),
    dict(id="word_freq", category="text",
         task="Write `top_words(text, n)` returning the `n` most frequent words as a list of (word, count) tuples. Words are case-insensitive runs of letters and apostrophes (so \"don't\" is one word); everything else separates words. Sort by count descending, then alphabetically for ties. If there are fewer than n distinct words, return them all.",
         hidden_tests='''
from solution import top_words
def test_basic(): assert top_words("a b a c b a", 2) == [("a",3),("b",2)]
def test_case_punct(): assert top_words("Hello, hello! HELLO? world.", 1) == [("hello",3)]
def test_ties(): assert top_words("b a c", 3) == [("a",1),("b",1),("c",1)]
def test_apostrophe(): assert top_words("don't don't do", 1) == [("don't",2)]
def test_digits_separate(): assert top_words("abc123abc", 1) == [("abc",2)]
def test_fewer(): assert top_words("one", 5) == [("one",1)]
'''),
    dict(id="valid_parens", category="parsing",
         task="Write `is_balanced(s)` that returns True if every bracket in `s` — (), [] and {} — is closed in the right order, and False otherwise. Any other characters are ignored.",
         hidden_tests='''
from solution import is_balanced
def test_ok(): assert is_balanced("([]{})") is True
def test_order(): assert is_balanced("([)]") is False
def test_other(): assert is_balanced("a(b)c[d]") is True
def test_unclosed(): assert is_balanced("((") is False
def test_extra_close(): assert is_balanced("())") is False
def test_empty(): assert is_balanced("") is True
'''),
    dict(id="flatten", category="data-structures",
         task="Write `flatten(obj)` that flattens arbitrarily nested lists and tuples into a single flat list, preserving order. Strings and bytes must be treated as single items, not iterated. Other values are kept as they are.",
         hidden_tests='''
from solution import flatten
def test_nested(): assert flatten([1,[2,[3,[4]]],5]) == [1,2,3,4,5]
def test_tuples(): assert flatten((1,(2,3),[4])) == [1,2,3,4]
def test_strings(): assert flatten(["ab",["cd"]]) == ["ab","cd"]
def test_bytes(): assert flatten([b"x",[b"y"]]) == [b"x",b"y"]
def test_empty(): assert flatten([[],[[]]]) == []
def test_deep():
    x = 1
    for _ in range(500): x = [x]
    assert flatten(x) == [1]
'''),
    dict(id="parse_duration", category="parsing",
         task="Write `parse_duration(s)` that converts strings like \"1h30m\", \"45s\", \"2h\", \"1h 5m 10s\" into a total number of seconds (int). Units are h, m, s, each at most once, in that order; spaces between parts are allowed. Raise ValueError for anything else, including an empty string, unknown units, a repeated unit or wrong order.",
         hidden_tests='''
from solution import parse_duration
def bad(s):
    try: parse_duration(s); return False
    except ValueError: return True
def test_full(): assert parse_duration("1h30m") == 5400
def test_spaces(): assert parse_duration("1h 5m 10s") == 3910
def test_single(): assert parse_duration("45s") == 45 and parse_duration("2h") == 7200
def test_empty(): assert bad("")
def test_unit(): assert bad("10d")
def test_repeat(): assert bad("1h2h")
def test_order(): assert bad("5m1h")
'''),
    dict(id="rle", category="text",
         task="Write `rle_encode(s)` and `rle_decode(s)` for run-length encoding where each run is written as count followed by the character, e.g. \"aaabcc\" -> \"3a1b2c\". Counts can have several digits (12 'x' -> \"12x\"). `rle_decode(rle_encode(s)) == s` must hold for any string without digits. Empty string encodes to empty string.",
         hidden_tests='''
from solution import rle_encode, rle_decode
def test_enc(): assert rle_encode("aaabcc") == "3a1b2c"
def test_multi(): assert rle_encode("x"*12) == "12x"
def test_dec(): assert rle_decode("12x1y") == "x"*12 + "y"
def test_empty(): assert rle_encode("") == "" and rle_decode("") == ""
def test_round():
    for s in ["abc", "zzzzzzzzzzzzzzzzzzzzzzz", "a b  c", "ééé!"]:
        assert rle_decode(rle_encode(s)) == s
'''),
    dict(id="matrix_spiral", category="algorithms",
         task="Write `spiral(matrix)` that returns the elements of a 2D list in clockwise spiral order starting at the top-left. The matrix may be empty or non-square (including a single row or a single column).",
         hidden_tests='''
from solution import spiral
def test_square(): assert spiral([[1,2,3],[4,5,6],[7,8,9]]) == [1,2,3,6,9,8,7,4,5]
def test_rect(): assert spiral([[1,2,3,4],[5,6,7,8],[9,10,11,12]]) == [1,2,3,4,8,12,11,10,9,5,6,7]
def test_row(): assert spiral([[1,2,3]]) == [1,2,3]
def test_col(): assert spiral([[1],[2],[3]]) == [1,2,3]
def test_empty(): assert spiral([]) == [] and spiral([[]]) == []
'''),
    dict(id="csv_line", category="parsing",
         task="Write `parse_csv_line(line)` that splits one CSV line into a list of string fields. Fields are separated by commas. A field may be wrapped in double quotes, in which case it can contain commas, and a doubled quote (\"\") inside it means a literal quote. Do not use the csv module.",
         hidden_tests='''
from solution import parse_csv_line
def test_plain(): assert parse_csv_line("a,b,c") == ["a","b","c"]
def test_quoted_comma(): assert parse_csv_line('"a,b",c') == ["a,b","c"]
def test_escaped_quote(): assert parse_csv_line('"say ""hi""",x') == ['say "hi"',"x"]
def test_empty_fields(): assert parse_csv_line("a,,c,") == ["a","","c",""]
def test_empty_line(): assert parse_csv_line("") == [""]
'''),
    dict(id="primes", category="math",
         task="Write `primes_up_to(n)` returning a list of all primes <= n in increasing order, using the Sieve of Eratosthenes. Return an empty list for n < 2.",
         hidden_tests='''
from solution import primes_up_to
def test_small(): assert primes_up_to(10) == [2,3,5,7]
def test_edge(): assert primes_up_to(2) == [2] and primes_up_to(1) == [] and primes_up_to(-5) == []
def test_inclusive(): assert primes_up_to(13)[-1] == 13
def test_count(): assert len(primes_up_to(100000)) == 9592
'''),
    dict(id="anagram_groups", category="text",
         task="Write `group_anagrams(words)` that groups words that are anagrams of each other. Return a list of groups; each group keeps the words in their original input order, and groups are ordered by the position of their first word in the input. Comparison is case-sensitive.",
         hidden_tests='''
from solution import group_anagrams
def test_basic(): assert group_anagrams(["eat","tea","tan","ate","nat","bat"]) == [["eat","tea","ate"],["tan","nat"],["bat"]]
def test_empty(): assert group_anagrams([]) == []
def test_case(): assert group_anagrams(["ab","BA","ba"]) == [["ab","ba"],["BA"]]
def test_dupes(): assert group_anagrams(["a","a"]) == [["a","a"]]
'''),
    dict(id="semver", category="parsing",
         task="Write `compare_versions(a, b)` for semantic version strings \"MAJOR.MINOR.PATCH\" with an optional pre-release suffix after a hyphen (e.g. \"1.0.0-alpha\"). Return -1, 0 or 1. Numeric parts compare as numbers. A version with a pre-release is lower than the same version without one. Pre-release strings compare dot-separated identifier by identifier: numeric identifiers compare numerically and are lower than alphanumeric ones; if all shared identifiers are equal, the one with fewer identifiers is lower.",
         hidden_tests='''
from solution import compare_versions as c
def test_numeric(): assert c("1.10.0","1.9.0") == 1
def test_equal(): assert c("2.0.0","2.0.0") == 0
def test_pre_lower(): assert c("1.0.0-alpha","1.0.0") == -1
def test_pre_order():
    seq = ["1.0.0-alpha","1.0.0-alpha.1","1.0.0-alpha.beta","1.0.0-beta","1.0.0-beta.2","1.0.0-beta.11","1.0.0-rc.1","1.0.0"]
    for x, y in zip(seq, seq[1:]): assert c(x, y) == -1 and c(y, x) == 1
'''),
    dict(id="moving_average", category="data",
         task="Write `moving_average(values, window)` returning a list of the averages of every full window of consecutive values (as floats). If `window` is larger than the number of values, return an empty list. Raise ValueError if window is not a positive integer. Must be O(n).",
         hidden_tests='''
from solution import moving_average
def test_basic(): assert moving_average([1,2,3,4,5], 2) == [1.5,2.5,3.5,4.5]
def test_full(): assert moving_average([1,2,3], 3) == [2.0]
def test_too_big(): assert moving_average([1,2], 3) == []
def test_bad():
    for w in (0, -1):
        try: moving_average([1], w); assert False
        except ValueError: pass
def test_big():
    out = moving_average(list(range(200000)), 1000); assert len(out) == 199001 and out[0] == 499.5
'''),
    dict(id="deep_merge", category="data-structures",
         task="Write `deep_merge(a, b)` that returns a new dict combining dicts `a` and `b`. When both have the same key and both values are dicts, merge them recursively; otherwise `b`'s value wins. Neither input may be modified.",
         hidden_tests='''
from solution import deep_merge
def test_basic(): assert deep_merge({"x":1}, {"y":2}) == {"x":1,"y":2}
def test_override(): assert deep_merge({"x":1}, {"x":2}) == {"x":2}
def test_nested(): assert deep_merge({"a":{"b":1,"c":2}}, {"a":{"c":3,"d":4}}) == {"a":{"b":1,"c":3,"d":4}}
def test_type_change(): assert deep_merge({"a":{"b":1}}, {"a":5}) == {"a":5}
def test_no_mutation():
    a = {"a":{"b":1}}; b = {"a":{"c":2}}
    r = deep_merge(a, b); r["a"]["z"] = 9
    assert a == {"a":{"b":1}} and b == {"a":{"c":2}}
'''),
    dict(id="bank_account", category="oop",
         task="Write a class `BankAccount(owner, balance=0)` with `deposit(amount)`, `withdraw(amount)` and a read-only property `balance`. Amounts must be positive numbers, otherwise raise ValueError. Withdrawing more than the balance raises a custom exception `InsufficientFunds` (a subclass of Exception) and leaves the balance unchanged. Keep a `history` list of (operation, amount) tuples for successful operations, where operation is \"deposit\" or \"withdraw\".",
         hidden_tests='''
from solution import BankAccount, InsufficientFunds
def test_flow():
    a = BankAccount("x", 10); a.deposit(5); a.withdraw(3)
    assert a.balance == 12 and a.history == [("deposit",5),("withdraw",3)]
def test_overdraw():
    a = BankAccount("x", 10)
    try: a.withdraw(11); assert False
    except InsufficientFunds: pass
    assert a.balance == 10 and a.history == []
def test_bad_amount():
    a = BankAccount("x")
    for v in (0, -5):
        try: a.deposit(v); assert False
        except ValueError: pass
def test_read_only():
    a = BankAccount("x")
    try: a.balance = 100; assert False
    except AttributeError: pass
def test_subclass(): assert issubclass(InsufficientFunds, Exception)
'''),
    dict(id="topo_sort", category="algorithms",
         task="Write `topo_sort(deps)` where `deps` maps each task to a list of tasks it depends on. Return a list of all tasks (including ones that only appear as dependencies) such that every task comes after its dependencies. When several tasks are ready at the same time, take them in alphabetical order. Raise ValueError if there is a cycle.",
         hidden_tests='''
from solution import topo_sort
def test_basic(): assert topo_sort({"b":["a"],"c":["b"]}) == ["a","b","c"]
def test_alpha(): assert topo_sort({"d":[],"c":[],"a":["c","d"],"b":[]}) == ["b","c","d","a"]
def test_implicit(): assert topo_sort({"x":["y"]}) == ["y","x"]
def test_cycle():
    try: topo_sort({"a":["b"],"b":["a"]}); assert False
    except ValueError: pass
def test_self_cycle():
    try: topo_sort({"a":["a"]}); assert False
    except ValueError: pass
'''),
    dict(id="int_to_words", category="text",
         task="Write `number_to_words(n)` that spells out an integer from 0 to 999,999 in English, lowercase, e.g. 0 -> \"zero\", 21 -> \"twenty-one\", 105 -> \"one hundred five\", 12345 -> \"twelve thousand three hundred forty-five\". Use hyphens for 21-99, no \"and\", single spaces. Raise ValueError outside the range.",
         hidden_tests='''
from solution import number_to_words as w
def test_small(): assert w(0) == "zero" and w(13) == "thirteen" and w(21) == "twenty-one"
def test_hundred(): assert w(105) == "one hundred five" and w(100) == "one hundred"
def test_thousand(): assert w(12345) == "twelve thousand three hundred forty-five"
def test_round(): assert w(1000) == "one thousand" and w(200010) == "two hundred thousand ten"
def test_max(): assert w(999999) == "nine hundred ninety-nine thousand nine hundred ninety-nine"
def test_range():
    for n in (-1, 1000000):
        try: w(n); assert False
        except ValueError: pass
'''),
    dict(id="rate_limiter", category="systems",
         task="Write a class `TokenBucket(capacity, refill_per_sec, clock=time.monotonic)` implementing a token-bucket rate limiter. It starts full. `allow(cost=1)` returns True and removes `cost` tokens if enough are available, otherwise returns False and removes nothing. Tokens refill continuously at `refill_per_sec` up to `capacity`. `clock` is a function returning the current time in seconds, so tests can inject a fake clock.",
         hidden_tests='''
from solution import TokenBucket
class Clock:
    def __init__(self): self.t = 0.0
    def __call__(self): return self.t
def test_burst():
    c = Clock(); b = TokenBucket(3, 1, clock=c)
    assert [b.allow() for _ in range(4)] == [True, True, True, False]
def test_refill():
    c = Clock(); b = TokenBucket(2, 1, clock=c); b.allow(); b.allow()
    c.t = 0.5; assert b.allow() is False
    c.t = 1.0; assert b.allow() is True
def test_cap():
    c = Clock(); b = TokenBucket(2, 10, clock=c); c.t = 100
    assert b.allow(2) is True and b.allow() is False
def test_cost_no_partial():
    c = Clock(); b = TokenBucket(5, 1, clock=c); assert b.allow(6) is False; assert b.allow(5) is True
'''),
    dict(id="json_path", category="data",
         task="Write `get_path(data, path, default=None)` that reads a value from nested dicts and lists using a dotted path where list indexes are written in brackets, e.g. \"users[0].address.city\" or \"matrix[1][2]\". Return `default` if any step is missing (missing key, index out of range, or wrong type). Negative indexes are not allowed and count as missing.",
         hidden_tests='''
from solution import get_path
D = {"users":[{"name":"a","address":{"city":"Pune"}}], "matrix":[[1,2,3],[4,5,6]], "x": None}
def test_nested(): assert get_path(D, "users[0].address.city") == "Pune"
def test_double_index(): assert get_path(D, "matrix[1][2]") == 6
def test_missing(): assert get_path(D, "users[3].name", "?") == "?" and get_path(D, "nope") is None
def test_wrong_type(): assert get_path(D, "users.name", 0) == 0
def test_none_value(): assert get_path(D, "x", "d") is None
def test_negative(): assert get_path(D, "matrix[-1]", "d") == "d"
'''),
    dict(id="calc", category="parsing",
         task="Write `evaluate(expr)` that evaluates an arithmetic expression string with non-negative integers and decimals, + - * /, parentheses, unary minus and spaces, following normal precedence (left-associative). Return a float. Do not use eval or exec. Raise ValueError for malformed input and ZeroDivisionError for division by zero.",
         hidden_tests='''
from solution import evaluate as e
def test_prec(): assert e("2 + 3 * 4") == 14
def test_paren(): assert e("(2 + 3) * 4") == 20
def test_left_assoc(): assert e("8 - 3 - 2") == 3 and e("8 / 4 / 2") == 1
def test_unary(): assert e("-3 + 5") == 2 and e("2 * -(1 + 1)") == -4
def test_decimal(): assert abs(e("0.1 + 0.2") - 0.3) < 1e-9
def test_bad():
    for s in ("2 +", "(1", "1 2", ""):
        try: e(s); assert False, s
        except ValueError: pass
def test_zero():
    try: e("1/0"); assert False
    except ZeroDivisionError: pass
'''),
    dict(id="chunk_text", category="text",
         task="Write `chunk_text(text, max_chars, overlap)` that splits text into chunks for a RAG pipeline. Split on whitespace into words and pack words greedily so that each chunk (words joined by single spaces) is at most `max_chars` long. Each new chunk starts with the last words of the previous chunk whose joined length is at most `overlap` characters (as many whole words as fit). If the overlap words plus the next word would not fit, start the new chunk without overlap. Never emit a chunk that holds only overlap words. A single word longer than `max_chars` becomes its own chunk. Return a list of strings; empty or whitespace-only text gives [].",
         hidden_tests='''
from solution import chunk_text
def test_no_overlap(): assert chunk_text("a b c d e", 3, 0) == ["a b", "c d", "e"]
def test_overlap(): assert chunk_text("one two three four", 9, 3) == ["one two", "two three", "four"]
def test_overlap_dropped_when_no_room(): assert chunk_text("aa bb cccc", 5, 2) == ["aa bb", "cccc"]
def test_limits():
    text = " ".join(f"w{i}" for i in range(200))
    for ch in chunk_text(text, 50, 10): assert len(ch) <= 50
def test_covers_all_words():
    text = " ".join(f"w{i}" for i in range(200))
    seen = set(w for ch in chunk_text(text, 40, 8) for w in ch.split())
    assert seen == set(text.split())
def test_long_word(): assert chunk_text("tiny enormousword x", 5, 0) == ["tiny", "enormousword", "x"]
def test_empty(): assert chunk_text("   ", 10, 2) == []
'''),
]
