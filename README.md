# Code and data for Who Owns the AI Economy?

Code and data behind the two computed figures in
[**"Who Owns the AI Economy?"**](https://silviupitis.com/blog/2026/who-owns-the-ai-economy/).

| Directory | Essay figure | What it computes |
|---|---|---|
| [`figure3-club/`](figure3-club/) | **Figure 3**, the enforcement-club ledger | What each country collects as it joins a club that taxes large firms according to where they sell, and what a holdout leaves on the table |
| [`figure4-fund/`](figure4-fund/) | **Figure 4**, the capped-fund dividend paths | A fifty-year owner's dividend per U.S. person under three AI scenarios, combining cash payouts from a 20%-capped public fund with in-kind surplus share grants |

## How the figure bases relate

Figure 3 is a one-year allocation snapshot over $126.693 trillion of worldwide
listed equity: $62.186 trillion in the United States and $64.507 trillion
elsewhere. Private firms are excluded because no comprehensive,
internationally comparable valuation series is available.

Figure 4 models the domestic base alone: large U.S.-listed firms, where a 1%
gross charge on the $62.2 trillion listed-value anchor is $622 billion. Its
headline in-kind share-grant valuation holds covered market value at
`(62.2 / 32) * 0.8 = 1.555` times GDP, with a discounted-cash-flow valuation
computed alongside it as a sensitivity.

## Quickstart

Python 3.10 or later is required. Node.js is optional and is used only for the
browser-model tests.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt

# Figure 3
cd figure3-club
python3 figure3.py
python3 figure3.py --render

# Figure 4
cd ../figure4-fund
python3 -m unittest -v
python3 figure4.py
python3 figure4.py --render
node web/test_models.js
```

Rendering the PNG assets requires Cairo / librsvg (or `cairosvg`). Figure 4's
numerical reports and tests use only the Python standard library; Figure 3 uses
`numpy`.

## AI Disclosure

The code, documentation, and data in this repo were written and sourced largely
by Claude, GPT, and Gemini, working from my specifications. I reviewed the
modeling logic and assumptions and spot checked the data. How AI contributed to
the essay itself is described in the
[acknowledgements](https://silviupitis.com/blog/2026/who-owns-the-ai-economy/#acknowledgements).

## License

MIT. See [LICENSE](LICENSE).
