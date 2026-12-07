# Nano Banana Pro ecommerce batch CLI

**TL;DR** — One product image costs **$0.026 at 1K, $0.030 at 2K, or $0.034 at 4K**. One of each costs $0.090. The catalog comparison rates are $0.134, $0.134 and $0.240 per image.

## Quickstart

Use Python 3.9+ and the included CSV. The first command estimates the entire batch offline. The second generates one image per SKU after checking the public rates.

```bash
python catalog.py products.csv --budget 0.09
python catalog.py products.csv --budget 0.09 --submit --out output/catalog-01
```

Enter a unique SKU, a product description and one of `1k`, `2k`, `4k` per row. Wrap descriptions containing commas in CSV quotes.

## Environment

For paid calls, create a ClipRelay API key and load it into the process running the client. In Bash, read it without echo or shell history.

```bash
read -rsp "ClipRelay API key: " CLIPRELAY_API_KEY && export CLIPRELAY_API_KEY
printf "\n"
```

In PowerShell 7, use the following in the same session.

```powershell
$env:CLIPRELAY_API_KEY = Read-Host 'ClipRelay API key' -MaskInput
```

## Budget and output

The CLI prices every row before the first submission and rejects an over-budget batch. It checks the live unit rate again immediately before each paid POST. The limit applies to this invocation's quoted USD total. A concurrent price change between the price check and the charge is outside the client's control.

Each row requests one square image. The output directory contains the API receipt, a numbered image file and `costs.csv` with the SKU, per-image quote and cumulative completed estimate. For signed URLs the CLI downloads the original file. Base64 responses are decoded to a file with the generic `.image` extension. Each invocation requires a fresh output directory.

## API and MCP

This Bash request makes one billable call using model `nano-banana-pro`.

```bash
curl -fsS https://cliprelayai.com/v1/images/generations \
  -H "Authorization: Bearer $CLIPRELAY_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"nano-banana-pro","prompt":"Square ecommerce packshot of a ceramic travel mug.","resolution":"4k","n":1,"aspect_ratio":"1:1"}'
```

Connect an MCP client to `https://cliprelayai.com/mcp` using Streamable HTTP and the same bearer header. In an initialized session, pass these parameters to `tools/call`.

```json
{
  "name": "generate_image",
  "arguments": {
    "model": "nano-banana-pro",
    "prompt": "Square ecommerce packshot of a ceramic travel mug.",
    "resolution": "4k",
    "aspect_ratio": "1:1"
  }
}
```

## FAQ

**What happens if a request times out?** The cost report retains a submitting record. Reconcile it with request history, then create a CSV of the remaining SKUs before running a new batch.

**Can different products use different sizes?** Yes. Set the resolution on each row. The sample orders one of each for a budget of $0.090.

## Pricing sources and license

The bundled retail snapshot is dated December 7, 2026. Estimates are in USD. Check current rates before a production run. [Pricing snapshot](pricing.json) · [ClipRelay pricing](https://cliprelayai.com/pricing) · [API reference](https://cliprelayai.com/openapi.json)

The starter code is available under the [MIT License](LICENSE).
