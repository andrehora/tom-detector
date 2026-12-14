# tom-detector

Detects Tests Obsessed by Methods (TOM): tests that call one method and run several of its paths, as defined in [Test Behaviors, Not Methods! Detecting Tests Obsessed by Methods](https://arxiv.org/pdf/2602.00761) (Hora & Zaidman, ICPC '26). It runs on top of [SpotFlow](https://github.com/andrehora/spotflow) and requires **Python 3.15**.

For each test, it counts:

| Column | Meaning |
| --- | --- |
| methods | Distinct app methods the test calls directly |
| paths | Distinct paths (sets of lines run by one call) in those methods |
| calls | Direct calls to those methods |

Only direct calls (no other app method between the test and the call) to methods with two or more paths in the whole run are counted. A few noisy methods and callers are ignored (`IGNORED_METHODS` and `IGNORED_CALLERS` in [tom_detector/runner.py](tom_detector/runner.py)).

A test is reported when it has 1 method, 2+ paths, no decorator and more than one line of code.

## Setup

```sh
# 1. Download tom-detector, and SpotFlow inside it
git clone https://github.com/andrehora/tom-detector
cd tom-detector
git clone https://github.com/andrehora/spotflow

# 2. Create a Python 3.15 virtual environment and activate it
python3.15 -m venv .venv
source .venv/bin/activate

# 3. Install SpotFlow first (otherwise pip looks for it on PyPI), then tom-detector
pip install -e ./spotflow
pip install -e .
```

## Usage

`-t` is the target module (the app code); the rest is the test command.

A unittest suite (here, the standard library's `calendar`):

```sh
python -m tom_detector -t calendar test.test_calendar
```

A pytest suite (here, [click](https://github.com/pallets/click), run from its clone, with click installed in the same venv):

```sh
cd click
python -m tom_detector -t click pytest tests
```

`-arg` names the report (default: the first `-t`). Reports go to `reports/` in the tom-detector folder, wherever the command runs:

- `reports/csv/<name>/tests.csv`: one row per test
- `reports/html/<name>/index.html`: sortable table, with one page per test showing its paths
