set -eu
export TMPDIR=/dev/shm
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
pin=$(cut -d' ' -f1 USGS-SHA256)
python -I public_import.py usgs-potomac-dec2024.rdb --source-sha256 "$pin" > "$w/packet.json"
hash=$(sha256sum "$w/packet.json"|cut -d' ' -f1)
mkdir "$w/out"
python -I restore_copy.py "$w/packet.json" --packet-sha256 "$hash" --workspace "$w/out" --name restored.sqlite > "$w/result.json"
python - "$w" <<'PY'
from pathlib import Path
from decimal import Decimal
import hashlib,json,sqlite3,sys,re
w=Path(sys.argv[1])
# Independent raw-line extraction rather than the importer's CSV/parser implementation.
raw=Path('usgs-potomac-dec2024.rdb').read_text()
expected=dict(re.findall(r'^USGS\t01646500\t(2024-12-[0-9]{2})\t([0-9.]+)\tA[^\r\n]*$',raw,re.M))
assert len(expected)==31
p=w/'out'/'restored.sqlite'; db=sqlite3.connect(p.as_uri()+'?immutable=1&mode=ro',uri=True)
result={k.removeprefix('reading-'):v.decode().removesuffix(' cfs') for k,v in db.execute('SELECT record_id,body FROM restore_records')}
assert result==expected
packet=json.loads((w/'packet.json').read_text());result_report=json.loads((w/'result.json').read_text())
assert hashlib.sha256(p.read_bytes()).hexdigest()==packet['snapshot_sha256']
assert result_report['local_copy_verify_ns']>0 and result_report['declared_incident_restore_seconds']==720
stamp=dict(rows=len(result),sum_daily_discharge_values=str(sum(Decimal(x) for x in result.values())),sqlite_sha256=packet['snapshot_sha256'],local_copy_verify_ns=result_report['local_copy_verify_ns'])
print(json.dumps(stamp,sort_keys=True))
# A digest-valid but content-incomplete native snapshot must not be materialized.
out=w/'incomplete.sqlite'
dst=sqlite3.connect(out);db.backup(dst);db.close();dst.execute('delete from restore_records where record_id=?',('reading-2024-12-15',));dst.commit();dst.close()
import base64
native=out.read_bytes();packet['snapshot_base64']=base64.b64encode(native).decode();packet['snapshot_sha256']=hashlib.sha256(native).hexdigest()
(w/'missing-row.json').write_text(json.dumps(packet))
PY
code=0; python -I restore_copy.py "$w/missing-row.json" --packet-sha256 "$(sha256sum "$w/missing-row.json"|cut -d' ' -f1)" --workspace "$w/out" --name incomplete.sqlite > "$w/negative" || code=$?
test "$code" = 1; grep -q '"state": "incomplete"' "$w/negative"; test ! -e "$w/out/incomplete.sqlite"
code=0; python -I restore_copy.py "$w/packet.json" --packet-sha256 "$hash" --workspace "$w/out" --name restored.sqlite > "$w/overwrite" || code=$?
test "$code" = 1; grep -q destination_exists "$w/overwrite"
