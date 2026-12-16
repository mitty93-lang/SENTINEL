"""Fictional passive release-readiness cases; no package/device execution."""
import hashlib, json, pathlib, subprocess, sys, tempfile
HERE=pathlib.Path(__file__).resolve().parent
A='http://schemas.android.com/apk/res/android'
M='<manifest xmlns:android="%s" package="sample.review"><application %%s>%%s</application></manifest>'%A
T='<activity android:name=".Internal" android:exported="false" %s />'
L='<activity-alias android:name=".Launch" android:targetActivity="sample.review.Internal" android:exported="true"><intent-filter><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent-filter></activity-alias>'
def cli(path,name,b,c):
 data={'policy':b'{"approved_launchers":{".Launch":"activity-alias"}}','before':b.encode(),'after':c.encode()}
 cmd=[sys.executable,str(HERE/'surface.py')]
 for k,v in data.items():
  f=path/k; f.write_bytes(v); cmd.extend(['--'+k,str(f),'--'+k+'-sha',hashlib.sha256(v).hexdigest()])
 o=path/name
 r=subprocess.run(cmd+['--receipt',str(o)],capture_output=True);return r.returncode,json.loads(o.read_bytes()) if o.exists() else None,data
good=M%('',T%''+L); off=M%('android:enabled="false"',T%''+L)
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d)
 code,o,data=cli(p,'fixed',off,good)
 assert code==0 and o['closed']==[['.Launch','approved_launcher_not_available']]
 assert all(o[k+'_sha256']==hashlib.sha256(v).hexdigest() for k,v in data.items())
 code,o,_=cli(p,'app-off',good,off); assert code==1 and o['after']==[['.Launch','approved_launcher_not_available']]
 code,o,_=cli(p,'target-off',good,M%('',T%'android:enabled="false"'+L)); assert code==1 and o['after']==[['.Launch','approved_launcher_not_available']]
 code,o,_=cli(p,'target-alias-forward',good,M%('',L+T%'')); assert code==2 and o is None
 duplicate='<activity android:name="sample.review.Internal" android:exported="false" />'
 code,o,_=cli(p,'same-component',good,M%('',T%''+duplicate+L)); assert code==2 and o is None
print('Five release-gate CLI cases: disabled application/target hold, exact restoration, forward reference and duplicate canonical component rejected.')
