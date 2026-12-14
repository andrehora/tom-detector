# TOM Detector

Detects *Tests Obsessed by Methods* (TOM): a test method that covers multiple paths of a single production method.
These tests can usually be split into smaller tests, each verifying a single behavior. 

Example report: [test_setfirstweekday](https://andrehora.github.io/tom-detector/html/calendar/__main__.CalendarTestCase.test_setfirstweekday.html), a TOM test that could be split into three focused tests.

Paper: [Test Behaviors, Not Methods! Detecting Tests Obsessed by Methods](https://arxiv.org/pdf/2602.00761) (ICPC 2026).

## Why

Testing best practices say that each test should verify a single behavior. Tests that verify several behaviors lack focus: they are harder to understand and maintain, and their names cannot describe what they check. A focused test can be named after the behavior it verifies, so when it fails, the name points to the behavior that broke.

For example, [test_setfirstweekday](https://github.com/python/cpython/blob/5e58eaad7c58df58dfa8ea549c87996e01dd1077/Lib/test/test_calendar.py#L579-L588) (from the standard library's `test_calendar`) calls [calendar.setfirstweekday](https://github.com/python/cpython/blob/5e58eaad7c58df58dfa8ea549c87996e01dd1077/Lib/calendar.py#L834-L837) and covers its three paths: (1) a `TypeError`, (2) an `IllegalWeekdayError`, and (3) a valid input. Each path is a separate behavior that could be its own test:

![test_setfirstweekday covers 3 paths of setfirstweekday](test_setfirstweekday.png)

See its [tom-detector report](https://andrehora.github.io/tom-detector/html/calendar/__main__.CalendarTestCase.test_setfirstweekday.html).

Splitting it into one test per path gives focused tests with the same coverage.

```python
# Path 1: TypeError
def test_setfirstweekday_wrong_type(self):
    self.assertRaises(TypeError, calendar.setfirstweekday, 'flabber')

# Path 2: IllegalWeekdayError (ValueError)
def test_setfirstweekday_out_of_range(self):
    self.assertRaises(ValueError, calendar.setfirstweekday, -1)
    self.assertRaises(ValueError, calendar.setfirstweekday, 200)

# Path 3: valid input
def test_setfirstweekday_valid(self):
    orig = calendar.firstweekday()
    calendar.setfirstweekday(calendar.SUNDAY)
    self.assertEqual(calendar.firstweekday(), calendar.SUNDAY)
    calendar.setfirstweekday(calendar.MONDAY)
    self.assertEqual(calendar.firstweekday(), calendar.MONDAY)
    calendar.setfirstweekday(orig)
```

## Setup

tom-detector requires Python 3.15.

```sh
# 1. Download tom-detector, and SpotFlow inside it
git clone https://github.com/andrehora/tom-detector
cd tom-detector
git clone https://github.com/andrehora/spotflow

# 2. Create a Python virtual environment and activate it
python -m venv .venv
source .venv/bin/activate

# 3. Install SpotFlow first (otherwise pip looks for it on PyPI), then tom-detector
pip install -e ./spotflow
pip install -e .
```

## Usage

`-t` is the target module (the app code); the rest is the test command.

A unittest suite (here, the standard library's [`calendar`](https://github.com/python/cpython/blob/5e58eaad7c58df58dfa8ea549c87996e01dd1077/Lib/calendar.py), tested by [`test_calendar`](https://github.com/python/cpython/blob/5e58eaad7c58df58dfa8ea549c87996e01dd1077/Lib/test/test_calendar.py)):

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

The other arguments are those of `python -m spotflow`.

## Example of TOM reports

### Python standard library

| Module | TOM Report |
| --- | --- |
| [base64](https://github.com/python/cpython/blob/5e58eaad7c58df58dfa8ea549c87996e01dd1077/Lib/base64.py) | [index.html](https://andrehora.github.io/tom-detector/html/base64/index.html) |
| [calendar](https://github.com/python/cpython/blob/5e58eaad7c58df58dfa8ea549c87996e01dd1077/Lib/calendar.py) | [index.html](https://andrehora.github.io/tom-detector/html/calendar/index.html) |
| [contextlib](https://github.com/python/cpython/blob/5e58eaad7c58df58dfa8ea549c87996e01dd1077/Lib/contextlib.py) | [index.html](https://andrehora.github.io/tom-detector/html/contextlib/index.html) |
| [copy](https://github.com/python/cpython/blob/5e58eaad7c58df58dfa8ea549c87996e01dd1077/Lib/copy.py) | [index.html](https://andrehora.github.io/tom-detector/html/copy/index.html) |
| [difflib](https://github.com/python/cpython/blob/5e58eaad7c58df58dfa8ea549c87996e01dd1077/Lib/difflib.py) | [index.html](https://andrehora.github.io/tom-detector/html/difflib/index.html) |
| [fractions](https://github.com/python/cpython/blob/5e58eaad7c58df58dfa8ea549c87996e01dd1077/Lib/fractions.py) | [index.html](https://andrehora.github.io/tom-detector/html/fractions/index.html) |
| [gettext](https://github.com/python/cpython/blob/5e58eaad7c58df58dfa8ea549c87996e01dd1077/Lib/gettext.py) | [index.html](https://andrehora.github.io/tom-detector/html/gettext/index.html) |
| [gzip](https://github.com/python/cpython/blob/5e58eaad7c58df58dfa8ea549c87996e01dd1077/Lib/gzip.py) | [index.html](https://andrehora.github.io/tom-detector/html/gzip/index.html) |
| [http.cookiejar](https://github.com/python/cpython/blob/5e58eaad7c58df58dfa8ea549c87996e01dd1077/Lib/http/cookiejar.py) | [index.html](https://andrehora.github.io/tom-detector/html/http.cookiejar/index.html) |
| [pprint](https://github.com/python/cpython/blob/5e58eaad7c58df58dfa8ea549c87996e01dd1077/Lib/pprint.py) | [index.html](https://andrehora.github.io/tom-detector/html/pprint/index.html) |
| [shlex](https://github.com/python/cpython/blob/5e58eaad7c58df58dfa8ea549c87996e01dd1077/Lib/shlex.py) | [index.html](https://andrehora.github.io/tom-detector/html/shlex/index.html) |
| [textwrap](https://github.com/python/cpython/blob/5e58eaad7c58df58dfa8ea549c87996e01dd1077/Lib/textwrap.py) | [index.html](https://andrehora.github.io/tom-detector/html/textwrap/index.html) |
| [timeit](https://github.com/python/cpython/blob/5e58eaad7c58df58dfa8ea549c87996e01dd1077/Lib/timeit.py) | [index.html](https://andrehora.github.io/tom-detector/html/timeit/index.html) |
| [urllib.parse](https://github.com/python/cpython/blob/5e58eaad7c58df58dfa8ea549c87996e01dd1077/Lib/urllib/parse.py) | [index.html](https://andrehora.github.io/tom-detector/html/urllib.parse/index.html) |
| [webbrowser](https://github.com/python/cpython/blob/5e58eaad7c58df58dfa8ea549c87996e01dd1077/Lib/webbrowser.py) | [index.html](https://andrehora.github.io/tom-detector/html/webbrowser/index.html) |

### Third-party projects

| Project | TOM Report |
| --- | --- |
| [arrow-py/arrow](https://github.com/arrow-py/arrow) | [index.html](https://andrehora.github.io/tom-detector/html/arrow/index.html) |
| [astanin/python-tabulate](https://github.com/astanin/python-tabulate) | [index.html](https://andrehora.github.io/tom-detector/html/tabulate/index.html) |
| [bottlepy/bottle](https://github.com/bottlepy/bottle) | [index.html](https://andrehora.github.io/tom-detector/html/bottle/index.html) |
| [mahmoud/boltons](https://github.com/mahmoud/boltons) | [index.html](https://andrehora.github.io/tom-detector/html/boltons/index.html) |
| [marshmallow-code/marshmallow](https://github.com/marshmallow-code/marshmallow) | [index.html](https://andrehora.github.io/tom-detector/html/marshmallow/index.html) |
| [msiemens/tinydb](https://github.com/msiemens/tinydb) | [index.html](https://andrehora.github.io/tom-detector/html/tinydb/index.html) |
| [pallets/click](https://github.com/pallets/click) | [index.html](https://andrehora.github.io/tom-detector/html/click/index.html) |
| [pallets/flask](https://github.com/pallets/flask) | [index.html](https://andrehora.github.io/tom-detector/html/flask/index.html) |
| [pallets/itsdangerous](https://github.com/pallets/itsdangerous) | [index.html](https://andrehora.github.io/tom-detector/html/itsdangerous/index.html) |
| [pallets/jinja](https://github.com/pallets/jinja) | [index.html](https://andrehora.github.io/tom-detector/html/jinja/index.html) |
| [pallets/werkzeug](https://github.com/pallets/werkzeug) | [index.html](https://andrehora.github.io/tom-detector/html/werkzeug/index.html) |
| [python-humanize/humanize](https://github.com/python-humanize/humanize) | [index.html](https://andrehora.github.io/tom-detector/html/humanize/index.html) |
| [Python-Markdown/markdown](https://github.com/Python-Markdown/markdown) | [index.html](https://andrehora.github.io/tom-detector/html/markdown/index.html) |
| [python-poetry/tomlkit](https://github.com/python-poetry/tomlkit) | [index.html](https://andrehora.github.io/tom-detector/html/tomlkit/index.html) |
| [tkem/cachetools](https://github.com/tkem/cachetools) | [index.html](https://andrehora.github.io/tom-detector/html/cachetools/index.html) |
