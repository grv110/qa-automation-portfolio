# QA automation portfolio

Two Python test projects for the same checkout rules. The browser and API fixtures are independent, so a failed check can be traced to one layer. Both use synthetic data. No account, payment service or external shop is involved.

| Project | Test methods | What the checks cover |
| --- | ---: | --- |
| [Browser checkout](test_checkout.py) | 5 | Shipping thresholds, invalid quantities, email recovery, repeat submissions and a 360 px mobile checkout |
| [Orders API](test_orders.py) | 7 | Creation, retrieval, distinct IDs, totals, invalid input, malformed JSON, media types and missing records |

## Run locally

Use Python 3.10 or later. Run these commands from the repository root in an activated virtual environment.

```sh
python -m unittest test_orders -v
python -m pip install "playwright>=1.48,<2"
python -m playwright install chromium
python -m unittest discover -v
```

The API suite uses only the Python standard library. It starts a temporary loopback server on a free port for each test. The browser suite loads an embedded shop in a new Chromium context for each case. Set CHROMIUM_PATH to use a local Chromium executable instead.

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
