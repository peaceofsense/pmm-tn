from pathlib import Path
from datetime import date, timedelta
import time
import csv
import requests
from tqdm import tqdm

START = date(2025, 1, 1)
END = date(2025, 12, 31)
OUTPUT = Path(__file__).resolve().parent.parent / 'data' / 'raw' / 'hydro-gen-CEA-daily-2025'
BASE_URL = 'https://npp.gov.in/public-reports/cea/daily/dgr'
XLS_SIGNATURE = bytes.fromhex('D0CF11E0A1B11AE1')


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    dates = [START + timedelta(days=i) for i in range((END - START).days + 1)]
    failed = []
    downloaded = skipped = 0
    with requests.Session() as session:
        session.headers.update({'User-Agent': 'Mozilla/5.0', 'Referer': 'https://npp.gov.in/dgrReports'})
        for day in tqdm(dates, desc='Downloading XLS reports'):
            filename = f'dgr2-{day:%Y-%m-%d}.xls'
            path = OUTPUT / filename
            if path.exists():
                with path.open('rb') as f:
                    if f.read(8) == XLS_SIGNATURE:
                        skipped += 1
                        continue
            url = f'{BASE_URL}/{day:%d-%m-%Y}/{filename}'
            for attempt in range(3):
                try:
                    response = session.get(url, timeout=60)
                    response.raise_for_status()
                    if not response.content.startswith(XLS_SIGNATURE):
                        raise ValueError('Response is not a binary XLS file')
                    temp = path.with_suffix('.xls.part')
                    temp.write_bytes(response.content)
                    temp.replace(path)
                    downloaded += 1
                    break
                except (requests.RequestException, ValueError, OSError) as exc:
                    if attempt == 2 or (isinstance(exc, requests.HTTPError) and exc.response is not None and exc.response.status_code in (403, 404)):
                        failed.append((day.isoformat(), str(exc), url))
                        tqdm.write(f'Failed: {filename}: {exc}')
                        break
                    time.sleep(3 * (attempt + 1))
            time.sleep(2)
            # Stop early if the guessed endpoint consistently fails.
            if not downloaded and len(failed) >= 3:
                print('First three attempted downloads failed. Verify the XLS endpoint before continuing.')
                break
    log = OUTPUT / 'failed_downloads.csv'
    with log.open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Date', 'Error', 'URL'])
        writer.writerows(failed)
    print(f'Output: {OUTPUT}\nDownloaded: {downloaded}\nSkipped: {skipped}\nFailed: {len(failed)}\nNot attempted: {len(dates)-downloaded-skipped-len(failed)}')


if __name__ == '__main__':
    main()