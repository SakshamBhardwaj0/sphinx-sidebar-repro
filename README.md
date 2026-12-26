# Sphinx sidebar regression test

Reproduce [Sphinx #13012](https://github.com/sphinx-doc/sphinx/issues/13012)
by building a small documentation site with two navigation trees.
On the affected revision, Charlie's sidebar shows only Alpha. It should
show Alpha, Bravo and Charlie, with Charlie marked as the current page.

```text
index (or zguide)       orphan_root
       |                 /        \
       +----------> alpha        extra/bravo
                      |               |
                    delta        extra/charlie
```

Alpha belongs to both trees. Sphinx reports the parent whose name sorts
last. Renaming the project root from `index` to `zguide` changes the parent
selected for Alpha and Delta. Bravo and Charlie always belong to the
orphan tree.

## Run the comparison

Use Python 3.13 in a fresh virtual environment. Run the commands from
this repository. The two Sphinx revisions share a development version
number, so the second installation explicitly replaces the first.

### 1. Reproduce the bug

```sh
python -m pip install "https://github.com/sphinx-doc/sphinx/archive/456bf308c6fdf530a7f3e03098462470381bca93.zip"
python -m unittest -v test_sidebar
```

The upstream revision produced **16 failing subtests** across four builds.
Each failure identifies the builder, project root and page.

### 2. Test the proposed fix

```sh
python -m pip install --force-reinstall --no-deps "https://github.com/SakshamBhardwaj0/sphinx/archive/bb20c333de160948f1592c836683cc9a7980d2f4.zip"
python -m unittest -v test_sidebar
```

The [fork revision](https://github.com/SakshamBhardwaj0/sphinx/commit/bb20c333de160948f1592c836683cc9a7980d2f4)
passed all **40 page checks**. The standard library test runner reports
one test because each page runs as a subtest.

## Coverage

[The test](test_sidebar.py) builds temporary sites using Sphinx's basic
theme and a small sidebar template. For each combination of `html` or
`dirhtml` and `index` or `zguide`, it checks ten rendered pages for link
order, relative destinations and current-page highlighting. The fixture
also includes a standalone page, a generated index and a deliberate cycle.
The cycle should trigger circular toctree warnings.

## Provenance

This is an independent reproduction of the public issue. The proposed
fix lives on a personal fork. OpenAI Codex (GPT-6) generated the test,
documentation and repository setup, and ran the comparison against
both source revisions on Windows with Python 3.13.18.
