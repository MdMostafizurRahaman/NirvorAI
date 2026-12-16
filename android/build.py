from pathlib import Path
import subprocess as sp,os,secrets,zipfile,shutil,sys,json,hashlib
os.chdir(Path(__file__).resolve().parent)
root=Path.cwd()
jdk=Path(os.environ['JAVA_HOME'])/'bin'
java=jdk/'java.exe'
bt=root/'tools/build'
api=root/'tools/platform/android.jar'
ort=root/'tools/ort24/classes.jar'
out=root/'out'
def run(*args):
    sp.run(list(map(str,args)),check=True)
def build():
    sp.run([sys.executable,'android/compact.py'],cwd=root.parent,check=True)
    assets=out/'lite'
    abis=('arm64-v8a',)

    for path in ['out/classes','out/dex','keys']:
        Path(path).mkdir(exist_ok=True,parents=True)
    for name in ('scene.onnx','detect.onnx','labels.txt','vectors.bin','voice/obj88.wav','textdet.onnx','textrec.onnx','extra.bin','extra.txt','chartable.txt','voice/char41.wav'):
        if not (assets/name).is_file():raise ValueError(name)
    run(bt/'aapt2.exe','compile','--dir','res','-o',out/'resources.zip')
    run(bt/'aapt2.exe','link','-I',api,'--manifest','AndroidManifest.xml','-o',out/'app-base.apk',
        '-A',assets,'-0','onnx',out/'resources.zip')
    run(jdk/'javac.exe','-encoding','UTF-8','-source','8','-target','8','-Xlint:-options',
        '-bootclasspath',api,'-classpath',str(ort)+os.pathsep+str(bt/'core-lambda-stubs.jar'),
        '-d',out/'classes',*Path('src').glob('*.java'))
    run(jdk/'jar.exe','cf',out/'code.jar','-C',out/'classes','.')
    run(java,'-Xmx1024m','-cp',bt/'lib/d8.jar','com.android.tools.r8.D8','--min-api','26','--lib',api,
        '--output',out/'dex',out/'code.jar',ort)
    key=Path('keys/local.p12')
    pwd=Path('keys/local.pass')
    if not key.exists():
        pwd.write_text(secrets.token_hex(24),encoding="ascii")
        run(jdk/'keytool.exe','-genkeypair','-keystore',key,'-storetype','PKCS12','-storepass:file',pwd,
            '-alias','local','-keyalg','RSA','-keysize','3072','-validity','3650','-dname','CN=NirvorAI Local Research')
    with zipfile.ZipFile(out/'app-base.apk') as src, zipfile.ZipFile(out/'unsigned.apk','w') as z:
        for item in src.infolist():
            z.writestr(item.filename,src.read(item.filename),compress_type=item.compress_type)
        z.write(out/'dex/classes.dex','classes.dex',zipfile.ZIP_DEFLATED)
        for abi in abis:
            for f in (Path('tools/ort24/jni')/abi).glob('*.so'):
                z.write(f,'lib/'+abi+'/'+f.name,zipfile.ZIP_DEFLATED)
    run(bt/'zipalign.exe','-p','-f','4',out/'unsigned.apk',out/'aligned.apk')
    apk=root.parent/'NirvorAI.apk'
    signer=[java,'-jar',bt/'lib/apksigner.jar']
    run(*signer,'sign','--ks',key,'--ks-pass','file:'+str(pwd),'--ks-key-alias','local',
        '--v4-signing-enabled','false','--out',apk,out/'aligned.apk')
    run(*signer,'verify','--verbose',apk)
    run(bt/'zipalign.exe','-c','4',apk)
    perm=sp.check_output([str(bt/'aapt.exe'),'dump','permissions',str(apk)]).decode()
    print(perm)
    if "INTERNET" in perm or "CAMERA" not in perm or "RECORD_AUDIO" not in perm:raise ValueError('permissions')
    with zipfile.ZipFile(apk) as z:
        if z.testzip() is not None:raise ValueError('Corrupt APK')
        for f in assets.rglob("*"):
            if f.is_file() and z.read("assets/"+f.relative_to(assets).as_posix())!=f.read_bytes(): raise ValueError(str(f))
        for abi in abis:
            for name in ('libonnxruntime.so','libonnxruntime4j_jni.so'):
                z.getinfo("lib/"+abi+"/"+name)
    print("SHA256",hashlib.sha256(apk.read_bytes()).hexdigest(),apk.stat().st_size)
if __name__=='__main__':build()
