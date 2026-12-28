"""One bounded public GET per selected primary source; analysis stays offline."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
import urllib.error
import urllib.request

HERE = Path(__file__).resolve().parent


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def write(path, value):
    with path.open('x') as f:
        json.dump(value, f, sort_keys=True, separators=(',', ':'), allow_nan=False)
        f.write('\n')


def main():
    plan = json.loads((HERE/'requests.json').read_bytes())
    raw = HERE/'raw'
    raw.mkdir()
    opener = urllib.request.build_opener(NoRedirect())
    total = 0
    for item in plan['requests']:
        began = time.monotonic()
        receipt = {'request': item, 'recorded_at': datetime.now(timezone.utc).isoformat(),
            'request_manifest_sha256': hashlib.sha256((HERE/'requests.json').read_bytes()).hexdigest(),
            'transport': 'Python urllib HTTPS certificate verification; no redirects or retries',
            'original_HTTP_wire_bytes_preserved': False}
        try:
            with opener.open(item['url'], timeout=plan['maximum_seconds_each']) as response:
                receipt['HTTP_status'] = response.status
                # Deliberately omit transient cookies and request identifiers.
                headers = {k.lower(): v for k, v in response.headers.items()
                    if k.lower() in ['content-type', 'content-length', 'last-modified', 'etag',
                        'x-amz-meta-md5sum', 'x-amz-meta-sha256sum', 'x-amz-meta-mtime']}
                receipt['selected_HTTP_headers'] = headers
                assert response.status == 200
                cap = min(item['maximum_bytes'], plan['maximum_total_body_bytes']-total)
                body = response.read(cap+1)
                assert len(body) <= cap, 'body limit exceeded'
                if 'content-length' in headers:
                    assert len(body) == int(headers['content-length'])
                with (raw/item['path']).open('xb') as f:
                    f.write(body)
                total += len(body)
                receipt.update(status='ACQUIRED', bytes=len(body), sha256=hashlib.sha256(body).hexdigest(),
                    md5=hashlib.md5(body, usedforsecurity=False).hexdigest())
                receipt['S3_advertised_SHA256_match'] = receipt['sha256'] == headers['x-amz-meta-sha256sum'] if 'x-amz-meta-sha256sum' in headers else None
                receipt['S3_advertised_MD5_match'] = receipt['md5'] == headers['x-amz-meta-md5sum'] if 'x-amz-meta-md5sum' in headers else None
        except Exception as exc:
            receipt.update(status='NOT_ACQUIRED', exception=type(exc).__name__, error=str(exc))
        receipt['elapsed_seconds'] = round(time.monotonic()-began, 6)
        write(HERE/(item['id']+'-acquisition.json'), receipt)
        print(json.dumps({k: receipt[k] for k in ['status', 'request'] } | {'bytes': receipt.get('bytes'), 'error': receipt.get('error')}), flush=True)
    print(json.dumps({'total_source_body_bytes': total}), flush=True)


if __name__ == '__main__':
    main()
