import io
import json
import os
import xml.etree.ElementTree as ElementTree

import pytest

import coverage


@pytest.fixture(autouse=True)
def in_tmp(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for name in list(os.environ):
        if name.startswith("COVERAGE_"):
            monkeypatch.delenv(name)


def write(path, count):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as f:
        f.write("".join(f"v{i} = {i}\n" for i in range(1, count + 1)))


def measured(files, **options):
    """A Coverage object that says these lines of these files ran."""
    cov = coverage.Coverage(config_file=False, **options)
    data = cov.get_data()
    for context, lines in files.items():
        data.set_context(context)
        data.add_lines({os.path.abspath(name): nums for name, nums in lines.items()})
    return cov


def xml_report(cov, **kwargs):
    total = cov.xml_report(outfile="out.xml", **kwargs)
    return total, ElementTree.parse("out.xml").getroot()


def check_totals(root):
    lines = root.findall(".//class/lines/line")
    assert int(root.get("lines-valid")) == len(lines)
    assert int(root.get("lines-covered")) == sum(line.get("hits") != "0" for line in lines)


def by_file(root):
    return {
        c.get("filename"): [(int(n.get("number")), int(n.get("hits"))) for n in c.findall("lines/line")]
        for c in root.findall(".//class")
    }


def test_same_package_in_two_source_folders():
    write("project/settings/__init__.py", 3)
    write("testing/settings/__init__.py", 5)
    cov = measured({"": {
        "project/settings/__init__.py": [1, 2, 3],
        "testing/settings/__init__.py": [1],
    }}, source=["project", "testing"])
    total, root = xml_report(cov)
    classes = root.findall(".//class")
    assert sorted(len(c.findall("lines/line")) for c in classes) == [3, 5]
    check_totals(root)
    assert total == pytest.approx(50.0)


def test_three_folders_and_several_files():
    data = {}
    for i, folder in enumerate(["one", "two", "three"], 1):
        for name in ["app/__init__.py", "app/models.py", "app/sub/models.py", "main.py"]:
            write(f"{folder}/{name}", i + 1)
            data[f"{folder}/{name}"] = [1]
    cov = measured({"": data}, source=["one", "two", "three"])
    _, root = xml_report(cov)
    assert len(root.findall(".//class")) == 12
    check_totals(root)


def test_one_source_folder_is_unchanged():
    write("src/app/a.py", 2)
    write("src/app/b.py", 3)
    cov = measured({"": {"src/app/a.py": [1], "src/app/b.py": [1, 3]}}, source=["src"])
    _, root = xml_report(cov)
    assert by_file(root) == {"app/a.py": [(1, 1), (2, 0)], "app/b.py": [(1, 1), (2, 0), (3, 1)]}
    assert [p.get("name") for p in root.findall(".//package")] == ["app"]
    check_totals(root)


CONTEXTS = {"first": {"example.py": [1, 2]}, "second": {"example.py": [3]}, "third": {"other.py": [1]}}


@pytest.fixture
def cov():
    write("example.py", 4)
    write("other.py", 2)
    return measured(CONTEXTS)


@pytest.mark.parametrize("contexts, example, other", [
    (["first"], [1, 1, 0, 0], [0, 0]),
    (["second"], [0, 0, 1, 0], [0, 0]),
    (["first", "third"], [1, 1, 0, 0], [1, 0]),
    (None, [1, 1, 1, 0], [1, 0]),
])
def test_xml_and_lcov_use_the_chosen_contexts(cov, contexts, example, other):
    total, root = xml_report(cov, contexts=contexts)
    assert {k: [h for _, h in v] for k, v in by_file(root).items()} == {"example.py": example, "other.py": other}
    check_totals(root)
    expected = 100 * sum(example + other) / 6
    assert total == pytest.approx(expected)

    assert cov.lcov_report(outfile="out.lcov", contexts=contexts) == pytest.approx(expected)
    hits, name = {}, None
    for line in open("out.lcov"):
        key, _, value = line.strip().partition(":")
        if key == "SF":
            name = value
        elif key == "DA":
            hits.setdefault(name, []).append(int(value.split(",")[1]))
    assert hits == {"example.py": example, "other.py": other}

    assert cov.json_report(outfile="out.json", contexts=contexts) == pytest.approx(expected)
    with open("out.json") as f:
        files = json.load(f)["files"]
    assert files["example.py"]["executed_lines"] == [i for i, hit in enumerate(example, 1) if hit]
    assert cov.report(file=io.StringIO(), contexts=contexts) == pytest.approx(expected)


def test_reports_one_after_another(cov):
    """A report must not depend on the contexts of the report before it."""
    for contexts, covered in [(["first"], 2), (None, 4), (["third"], 1), (["first", "second"], 3)]:
        _, root = xml_report(cov, contexts=contexts)
        assert int(root.get("lines-covered")) == covered


def test_contexts_from_the_settings_file():
    write("example.py", 4)
    with open("settings.ini", "w") as f:
        f.write("[report]\ncontexts = second\n")
    data = coverage.CoverageData()
    for context, lines in CONTEXTS.items():
        data.set_context(context)
        data.add_lines({os.path.abspath(k): v for k, v in lines.items() if k == "example.py"})
    data.write()
    cov = coverage.Coverage(config_file="settings.ini")
    cov.load()
    _, root = xml_report(cov)
    assert by_file(root) == {"example.py": [(1, 0), (2, 0), (3, 1), (4, 0)]}
