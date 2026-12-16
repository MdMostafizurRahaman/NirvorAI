"""Recreate the OCR assets and local test fixtures from pinned checksums."""
from pathlib import Path
from urllib.request import urlopen
import hashlib
import onnxruntime as ort

base="https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/PP-OCRv4/"
fashion="https://raw.githubusercontent.com/zalandoresearch/fashion-mnist/master/data/fashion/t10k-"
files={
 "assets/textdet.onnx":(base+"det/ch_PP-OCRv4_det_mobile.onnx","d2a7720d45a54257208b1e13e36a8479894cb74155a5efe29462512d42f49da9"),
 "assets/textrec.onnx":(base+"rec/en_PP-OCRv4_rec_mobile.onnx","e8770c967605983d1570cdf5352041dfb68fa0c21664f49f47b155abd3e0e318"),
 "out/fashion.gz":(fashion+"images-idx3-ubyte.gz","346e55b948d973a97e58d2351dde16a484bd415d4595297633bb08f03db6a073"),
 "out/classes.gz":(fashion+"labels-idx1-ubyte.gz","67da17c76eaffca5446c3361aaab5c3cd6d1c2608764d35dfb1850b086bf8dd5")
}
root=Path(__file__).resolve().parent
for name,(url,digest) in files.items():
    dest=root/name
    dest.parent.mkdir(exist_ok=True)
    data=dest.read_bytes() if dest.exists() else urlopen(url,timeout=60).read()
    if hashlib.sha256(data).hexdigest()!=digest:raise ValueError(name)
    if not dest.exists():dest.write_bytes(data)
session=ort.InferenceSession(str(root/"assets/textrec.onnx"))
chars=session.get_modelmeta().custom_metadata_map["character"].replace("\n","")+" "
assert len(chars)==96
(root/"assets/chartable.txt").write_bytes(chars.encode("ascii"))
