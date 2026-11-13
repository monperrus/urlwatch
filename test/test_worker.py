import difflib
import itertools
import random
import time

from urlwatch.worker import _closest_history, _is_deletion_only


def _difflib_deletion_only(old_data, new_data):
    matcher = difflib.SequenceMatcher(None, old_data.splitlines(), new_data.splitlines(), autojunk=False)
    return all(tag in ('equal', 'delete') for tag, *_ in matcher.get_opcodes())


def test_deletion_only():
    assert _is_deletion_only('a\nb\nc', 'a\nc')
    assert _is_deletion_only('a\nb\nc', '')
    assert _is_deletion_only('a\nb', 'a\nb')
    assert not _is_deletion_only('a\nb\nc', 'a\nx\nc')
    assert not _is_deletion_only('a\nb\nc', 'c\na')  # reordering is not a deletion
    assert not _is_deletion_only('a\nb', 'a\nb\nb')  # duplicated line is an addition
    assert not _is_deletion_only('', 'a')


def _is_subsequence(new, old):
    return any(list(c) == new for c in itertools.combinations(old, len(new)))


def test_deletion_only_matches_definition_and_difflib():
    rng = random.Random(0)
    for _ in range(2000):
        old = [rng.choice('abcd') for _ in range(rng.randint(1, 8))]
        new = [rng.choice('abcd') for _ in range(rng.randint(1, 8))] if rng.random() < .5 \
            else [x for x in old if rng.random() < .7] or old[:1]
        result = _is_deletion_only('\n'.join(old), '\n'.join(new))
        assert result == _is_subsequence(new, old), (old, new)
        # difflib's matching is heuristic: it can miss a valid alignment, never invent one
        if _difflib_deletion_only('\n'.join(old), '\n'.join(new)):
            assert result, (old, new)


def test_closest_history():
    history = {'a\nb\nc\nd': 1, 'x\ny\nz\nw': 2, 'a\nb\nc\nX': 3}
    assert _closest_history('a\nb\nc\nd\ne', history) == 'a\nb\nc\nd'
    assert _closest_history('q\nr\ns', history) is None
    assert _closest_history('anything', {}) is None


def test_linear_time_on_large_input():
    old = '\n'.join(f'line {i % 5000}' for i in range(300_000))
    new = old.replace('line 42\n', 'changed\n', 1)
    start = time.monotonic()
    assert not _is_deletion_only(old, new)
    assert _closest_history(new, {old: 0}) == old
    assert time.monotonic() - start < 5
