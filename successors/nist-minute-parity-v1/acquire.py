"""Single-attempt bounded primary GETs; never write over an earlier body."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

HERE=Path(__file__).resolve().parent


def main():
    requests=json.loads((HERE/'requests.json').read_text());target=HERE/'source';target.mkdir(exist_ok=True)
    receipt=target/'acquisition.json';assert not receipt.exists();records=[]
    for item in requests['requests']:
        path=target/item['path'];assert not path.exists()
        cmd=['curl','-LsS','--max-redirs','0','--fail','--connect-timeout','8','--max-time','25','--max-filesize',str(item['maximum_bytes']),'--dump-header','-','--output',str(path)]
        if item['range']:cmd+=['--header','Range: '+item['range']]
        cmd.append(item['url']);r=subprocess.run(cmd,capture_output=True,timeout=35)
        text=r.stdout.decode('iso-8859-1');statuses=list(map(int,re.findall(r'^HTTP/\S+\s+(\d+)',text,re.M)));headers={}
        keep={'content-length','content-type','content-range','last-modified','etag','accept-ranges','x-amz-meta-sha256sum','x-amz-meta-md5sum','x-amz-meta-mtime'}
        for line in text.splitlines():
            if ':' in line:
                key,value=line.split(':',1)
                if key.lower() in keep:headers[key.lower()]=value.strip()
        raw=path.read_bytes() if path.exists() else b'';valid=r.returncode==0 and statuses==([206] if item['range'] else [200]) and len(raw)<=item['maximum_bytes']
        if item['range']:valid=valid and len(raw)==65536 and re.fullmatch(r'bytes 0-65535/[1-9]\d*',headers.get('content-range','')) is not None
        records.append({'request':item,'returncode':r.returncode,'HTTP_status_chain':statuses,'selected_headers':headers,'stderr':r.stderr.decode(errors='replace'),
            'status':'ACQUIRED' if valid else 'NOT_ADMITTED','body_bytes':len(raw),'body_sha256':hashlib.sha256(raw).hexdigest() if path.exists() else None,
            'body_md5':hashlib.md5(raw).hexdigest() if path.exists() else None,'body_exists':path.exists(),'complete_object':not bool(item['range']) and valid,
            'full_object_digest_verified':False,'HTTP_wire_bytes_preserved':False,'no_redirects_or_retries':True})
        print(json.dumps({'id':item['id'],'status':records[-1]['status'],'bytes':len(raw),'HTTP':statuses}),flush=True)
    assert sum(r['body_bytes'] for r in records)<=requests['maximum_total_body_bytes']
    value={'version':'en04/nist-minute-parity/acquisition/1.0.0','recorded_at':datetime.now(timezone.utc).isoformat(),'request_manifest_sha256':hashlib.sha256((HERE/'requests.json').read_bytes()).hexdigest(),
        'transport':'direct exec_command curl HTTPS;single attempt,no redirects or retries','records':records,'new_measurements':0,'partial_prefixes_are_full_objects':False}
    with receipt.open('x') as f:json.dump(value,f,sort_keys=True,separators=(',',':'));f.write('\n')


if __name__=='__main__':main()
