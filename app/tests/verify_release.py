"""Run from project root with $TOOLS pointing to Android SDK build tools."""
from pathlib import Path
import os,subprocess,zipfile,struct,hashlib,re
apk=Path('dist/RahaVoice-0.4.0.apk')
exe=Path('dist/RahaVoice-0.4.0-win-x64.exe')
tools=Path(os.environ['TOOLS'])
def tool(name,*args):
 return subprocess.check_output([tools/name,*args],text=True)
report=tool('apksigner','verify','--verbose','--print-certs',apk)
cert='f22b29c56a0bbe1899a9d51690772c94c2164281d7b39f438eb05eac04f0c518'
assert 'certificate SHA-256 digest: '+cert in report
assert all('Verified using v'+str(i)+' scheme (APK Signature Scheme v'+str(i)+'): true' in report for i in (2,3))
info=tool('aapt','dump','badging',apk)
assert "package: name='com.raha.voice' versionCode='9' versionName='0.4.0'" in info
tool('zipalign','-c','4',apk)
print('Android signature v2 + v3, signing certificate from 0.3.0 matched',cert)
print(info.splitlines()[0])
with zipfile.ZipFile(apk) as z:
 assert z.testzip() is None and 'classes.dex' in z.namelist()
 assert not any(n.endswith(('.p12','.jks','password.txt')) for n in z.namelist())
 ui=[p for p in Path('ui').rglob('*') if p.is_file()]
 for p in ui:assert z.read('assets/'+p.relative_to('ui').as_posix())==p.read_bytes(),p
 print('All',len(ui),'APK assets match source. Alignment and CRC passed.')
with exe.open('rb') as f:
 assert f.read(2)==b'MZ';f.seek(60);pe=struct.unpack('<I',f.read(4))[0];f.seek(pe)
 assert f.read(6)==b'PE\0\0\x64\x86'
 f.seek(pe+24);assert f.read(2)==b'\x0b\x02'
 f.seek(pe+24+68);assert f.read(2)==b'\x02\0'
 f.seek(pe+24+112+4*8);assert f.read(8)==bytes(8)
 print('Windows x64 PE32+ GUI, no Authenticode signature')
for p in (apk,exe):print(hashlib.sha256(p.read_bytes()).hexdigest(),p.name,p.stat().st_size)
