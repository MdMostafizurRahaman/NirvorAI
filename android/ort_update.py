from pathlib import Path
import setup,speech_setup
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
VERSION="1.24.3"
def desktop():
    url=f"https://repo.maven.apache.org/maven2/com/microsoft/onnxruntime/onnxruntime/{VERSION}/onnxruntime-{VERSION}.jar"
    with urlopen(url+".sha1",timeout=45) as f:digest=f.read().decode().strip()
    speech_setup.fetch(setup.root,"desktop24.jar",url,digest)
if __name__=="__main__":
    with ThreadPoolExecutor(2) as pool:
        jobs=[pool.submit(setup.fetch,("ort24",setup.ort.replace("1.20.0",VERSION),None)),pool.submit(desktop)]
        for j in jobs:j.result()
