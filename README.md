# QA automation portfolio

[![QA checks](https://github.com/grv110/qa-automation-portfolio/actions/workflows/tests.yml/badge.svg)](https://github.com/grv110/qa-automation-portfolio/actions) · [Interactive examples](https://grv110.github.io/portfolio/#api) · [Resume](Resume.md)

All fixtures use synthetic data. The API server binds only to loopback. No external app, account or payment service is involved.

| Suite | Scope |
| --- | --- |
| [Playwright checkout](test_checkout.py) | 5 tests repeated on Chromium, Firefox and WebKit for totals, email recovery, duplicate submissions, quantity limits and mobile layout |
| [Python HTTP contracts](test_orders.py) | 7 tests for creation, retrieval, invalid payloads and shipping calculations |
| [Chatbot and SQL](test_quality.py) | 5 synthetic reply checks plus 4 SQLite tests for constraints, transaction rollback and total reconciliation |
| [Postman / Newman](orders.postman_collection.json) | 6 requests with status and response assertions |
| [JMeter](orders.jmx) | 2 local users × 5 orders for a bounded smoke test, not a production benchmark |

## Run the Python suites

Use Python 3.12 in a virtual environment. From the repository root:

```sh
python -m pip install -r requirements.txt pytest allure-pytest
python -m playwright install chromium firefox webkit
python -m pytest -v --alluredir=results
BROWSER=firefox python -m pytest -v test_checkout.py --alluredir=results
BROWSER=webkit python -m pytest -v test_checkout.py --alluredir=results
```

On Windows PowerShell, set the browser with `$env:BROWSER="firefox"` before the command. For the offline API, SQL and chatbot checks alone use `python -m unittest test_orders test_quality -v` without installing dependencies. The browser tests load an embedded HTML fixture.

## Run the HTTP tools

Start the disposable fixture in one terminal. The data disappears when the process exits.

```sh
python -c 'from test_orders import HTTPServer,Orders; s=HTTPServer(("127.0.0.1",8765),Orders); s.orders={}; s.serve_forever()'
```

In a second terminal with Node, Java and JMeter installed, run:

```sh
npx --yes newman@6 run orders.postman_collection.json
jmeter -n -t orders.jmx -l orders.csv -e -o jmeter-report
npx --yes --package=allure-commandline@2 allure generate results --clean --single-file -o allure-report
```

Stop the fixture with Ctrl+C. Use a fresh output path for each JMeter run.

## Inspect CI evidence

Open [QA checks](https://github.com/grv110/qa-automation-portfolio/actions/workflows/tests.yml) and select a completed run. Download **QA-reports**, unzip it, then open the Allure or JMeter index.html locally. The archive includes JUnit XML and Newman JSON when their steps finish. Artifacts expire after 14 days and may require a GitHub login.

## What should happen?

A notebook costs ₹250. Shipping costs ₹50 below ₹1,000. Only whole quantities from 1 through 10 are valid.

| Input | Expected outcome |
| --- | --- |
| 3 notebooks | ₹800 including shipping |
| 4 notebooks | ₹1,000 with free shipping |
| 10 notebooks | ₹2,500 with free shipping |
| 0, 1.5 or 11 | UI blocks submission and API returns 422 |
| Invalid email | Checkout stays editable until the address is corrected |
| Malformed JSON | HTTP 400 with an invalid_json error |

## Try a regression

In a local copy of test_orders.py, change the shipping condition from `price < 1000` to `price <= 1000`. Run the API suite. The four-item case should catch an extra ₹50 charge. Restore the condition and rerun the suite.

These are demonstration fixtures. They do not exercise a real payment system, persistent database or production service.
