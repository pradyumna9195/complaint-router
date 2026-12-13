"""Cache the official CFPB archive bundles covering 2024 and 2025."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import subprocess

ARCHIVE = ("https://www.consumerfinance.gov/foia-requests/foia-electronic-reading-room/"
           "cfpb-consumer-complaint-database-narratives-archive/")
ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"


def download(url):
    path = RAW / url.rsplit("/", 1)[-1]
    if not path.exists():
        temp = path.with_suffix(".part")
        subprocess.run(["curl", "-fsSL", "--retry", "2", "--max-time", "300",
                        "-o", str(temp), url], check=True)
        temp.replace(path)
    print(f"{path.name}: {path.stat().st_size / 1e6:.1f} MB", flush=True)


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    page = subprocess.check_output(["curl", "-fsSL", "--max-time", "30", ARCHIVE], text=True)
    urls = sorted(set(re.findall(r'https://files\.consumerfinance\.gov/f/documents/CCDB_Export_(?:[5-9]|1[0-4])_[^"]+\.zip', page)))
    if len(urls) != 10:
        raise RuntimeError(f"Expected 10 archive files, found {len(urls)}")
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(download, urls))
