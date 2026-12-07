"""Generate one square product packshot per CSV row within a USD budget."""
import argparse
import base64
import csv
from decimal import Decimal
import json
import os
from pathlib import Path
import shutil
from urllib.parse import urljoin
from urllib.request import urlopen

from client import request

pricing = json.loads(Path(__file__).with_name("pricing.json").read_text(), parse_float=Decimal)
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("csv_file", type=Path)
parser.add_argument("--budget", required=True, type=Decimal)
parser.add_argument("--submit", action="store_true")
parser.add_argument("--out", type=Path, default=Path("output/batch"))
args = parser.parse_args()
if not args.budget.is_finite() or args.budget < 0:
    parser.error("Use a finite, nonnegative USD budget.")
with args.csv_file.open(encoding="utf-8-sig", newline="") as stream:
    rows = list(csv.DictReader(stream))
seen = set()
for row in rows:
    sku = row["sku"].strip()
    if not sku or sku in seen or not row["product"].strip() or row["resolution"] not in pricing["retail"]:
        parser.error("Use unique nonempty SKUs, product descriptions and 1k/2k/4k resolutions.")
    seen.add(sku)
if not rows:
    parser.error("CSV is empty.")


def current_rates():
    entry = request("/cliprelay-pricing", public=True)["data"]["models"][pricing["model"]]
    if entry.get("enabled") is not True:
        raise ValueError("Model unavailable.")
    rates = {k: Decimal(str(entry["retail"][k])) for k in pricing["retail"]}
    if any(not v.is_finite() or v <= 0 for v in rates.values()):
        raise ValueError("Invalid live price.")
    return rates


rates = current_rates() if args.submit else pricing["retail"]
total = sum(rates[r["resolution"]] for r in rows)
print(f"{len(rows)} images | estimated USD {total:.6f} | budget USD {args.budget}")
if total > args.budget:
    parser.error("Batch exceeds budget before submission.")
if not args.submit:
    raise SystemExit(0)
if not os.environ.get("CLIPRELAY_API_KEY", "").strip():
    parser.error("Set CLIPRELAY_API_KEY.")
args.out.mkdir(parents=True, exist_ok=False)
spent = Decimal(0)
with (args.out / "costs.csv").open("x", newline="", encoding="utf-8") as stream:
    report = csv.writer(stream)
    report.writerow(["sku", "resolution", "status", "quoted_usd", "completed_estimate_usd", "file"])
    for index, row in enumerate(rows, start=1):
        tier = row["resolution"]
        unit = current_rates()[tier]
        if spent + unit > args.budget:
            report.writerow([row["sku"], tier, "budget_stop", unit, spent, ""])
            raise SystemExit("Price changed. Stopped before the next paid request.")
        # Keep a durable intent if the response is lost. Never automatically repeat a POST.
        report.writerow([row["sku"], tier, "submitting", unit, spent, ""])
        stream.flush()
        payload = {"model": pricing["model"], "resolution": tier, "n": 1, "aspect_ratio": "1:1",
                   "prompt": "Square ecommerce packshot on a seamless white backdrop: " + row["product"]}
        response = request("/images/generations", payload)
        receipt = args.out / f"{index:04}.json"
        receipt.write_text(json.dumps(response), encoding="utf-8")
        item = response["data"][0]
        if item.get("b64_json"):
            filename = f"{index:04}.image"
            (args.out / filename).write_bytes(base64.b64decode(item["b64_json"], validate=True))
        elif item.get("url"):
            url = urljoin("https://cliprelayai.com/", item["url"])
            if not url.startswith("https://"):
                raise ValueError("Expected an HTTPS image URL.")
            # Signed media uses its own authorization. Send no API header to the CDN.
            with urlopen(url, timeout=120) as image:
                extensions = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}
                extension = extensions.get(image.headers.get_content_type(), "image")
                filename = f"{index:04}.{extension}"
                part = args.out / f"{index:04}.part"
                with part.open("xb") as out:
                    shutil.copyfileobj(image, out)
                if not part.stat().st_size:
                    raise ValueError("Empty media response. Inspect the saved receipt.")
                part.replace(args.out / filename)
        else:
            raise ValueError("Inspect saved receipt for missing image.")
        spent += unit
        report.writerow([row["sku"], tier, "completed", unit, spent, filename])
        stream.flush()
print(f"Completed {len(rows)} images | estimated USD {spent:.6f} | {args.out}")
