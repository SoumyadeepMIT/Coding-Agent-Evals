"""Merge keys, compared with a small independent implementation of the rules.

A mapping's own keys win. In a list of merged mappings, an earlier one wins over a
later one. If a mapping has more than one merge key, only the last one counts.
"""
import random
import time

import pytest
import yaml


def build(rng, count):
    """Return (document, expected) for a chain of mappings that merge earlier ones."""
    lines, values = [], []
    for i in range(count):
        items = []
        merges = []
        for _ in range(rng.choice([0, 1, 1, 1, 2]) if i else 0):
            if rng.random() < 0.5:
                sources = [rng.randrange(i)]
                text = f"*m{sources[0]}"
            else:
                sources = [rng.randrange(i) for _ in range(rng.randint(1, 3))]
                text = "[" + ", ".join(f"*m{s}" for s in sources) + "]"
            merges.append(sources)
            items.append(f"<<: {text}")
        own = {k: rng.randrange(100) for k in rng.sample("abcde", rng.randint(0, 3))}
        items += [f"{k}: {v}" for k, v in own.items()]
        rng.shuffle(items) if len(merges) < 2 else None
        lines.append(f"m{i}: &m{i} {{{', '.join(items)}}}")
        result = {}
        for source in reversed(merges[-1] if merges else []):
            result.update(values[source])
        result.update(own)
        values.append(result)
    return "\n".join(lines), {f"m{i}": v for i, v in enumerate(values)}


@pytest.mark.parametrize("loader", [yaml.SafeLoader, yaml.FullLoader, yaml.UnsafeLoader])
@pytest.mark.parametrize("seed", range(40))
def test_matches_reference(loader, seed):
    document, expected = build(random.Random(seed), 8)
    assert yaml.load(document, Loader=loader) == expected, document


def test_only_some_mappings_loaded():
    document = "\n".join([
        "defaults: &defaults {host: localhost, port: 80, debug: false}",
        "staging: &staging {<<: *defaults, host: staging}",
        "review: {<<: [*staging, *defaults], debug: true}",
    ])
    assert yaml.safe_load(document)["review"] == {"host": "staging", "port": 80, "debug": True}


def test_repeated_merges_stay_fast():
    width, levels = 9, 7
    lines = ["n0: &n0 {" + ", ".join(f"k{i}: {i}" for i in range(width)) + "}"]
    for level in range(1, levels + 1):
        for i in range(width):
            lines.append(f"x{level}_{i}: &x{level}_{i} {{<<: *n{level - 1}}}")
        lines.append(f"n{level}: &n{level} {{<<: [" + ", ".join(f"*x{level}_{i}" for i in range(width)) + "]}")
    start = time.perf_counter()
    loaded = yaml.safe_load("\n".join(lines))
    assert loaded[f"n{levels}"] == {f"k{i}": i for i in range(width)}
    assert time.perf_counter() - start < 10
