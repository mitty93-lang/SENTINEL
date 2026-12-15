set -eu
go() {
  f=$1; name=$2; expect=$3; code=0
  python -I restore_qualify.py "$f" --expected-packet-sha256 "$(sha256sum "$f"|cut -d' ' -f1)" > "$tmp" || code=$?
  test "$code" = "$expect"
  python -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d["state"]==sys.argv[2],d; assert d["declared_restore_seconds"]==720 and d["declared_recovery_point_age_seconds"]==300' "$tmp" "$name"
}
tmp=$(mktemp -p /dev/shm)
go complete.json content_verified 0
go incomplete.json incomplete 1
go corrupt.json corrupted 1
go missing.json missing 1
rc=0; python -I restore_qualify.py complete.json --expected-packet-sha256 "$(printf '%064d' 0)" >/dev/null 2>&1 || rc=$?
test "$rc" = 2
