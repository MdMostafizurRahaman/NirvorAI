"""Store large weights as signed bytes. Constant Cast + Mul restores FP32 at load."""
import onnx, numpy as np
from onnx import helper as H,numpy_helper as N,TensorProto as T
from pathlib import Path
from shutil import copytree
src=Path("android/assets")
out=Path("android/out/lite")
copytree(src,out,dirs_exist_ok=True)
for f in src.glob("*.onnx"):
    model=onnx.load(f)
    g=model.graph
    weights=list(g.initializer)
    for node in list(g.node):
        if node.op_type=="Constant" and node.attribute[0].type==onnx.AttributeProto.TENSOR:
            w=node.attribute[0].t
            if w.data_type==T.FLOAT and len(w.dims)>=2 and np.prod(w.dims)>=512:
                w.name=node.output[0]
                weights.append(w)
                g.node.remove(node)
    del g.initializer[:]
    ops=[]
    for i,w in enumerate(weights):
        if w.data_type!=T.FLOAT or len(w.dims)<2 or np.prod(w.dims)<512:
            g.initializer.append(w)
            continue
        a=N.to_array(w)
        if f.name.startswith("text") or a.size<12000:
            key="half_"+str(i)
            g.initializer.append(N.from_array(a.astype("f2"),key))
            ops.append(H.make_node("Cast",[key],[w.name],to=T.FLOAT))
            continue
        axis=tuple(range(1,a.ndim)) if a.ndim>2 else (0,)
        scale=np.maximum(np.max(np.abs(a),axis=axis,keepdims=True)/127,1e-12).astype('f')
        q=np.rint(a/scale).clip(-127,127).astype('i1')
        k="nirvor_"+str(i)
        g.initializer.extend([N.from_array(q,k),N.from_array(scale,k+"scale")])
        ops.extend([H.make_node("Cast",[k],[k+"float"],to=T.FLOAT),H.make_node("Mul",[k+"float",k+"scale"],[w.name])])
    nodes=ops+list(g.node)
    del g.node[:]
    g.node.extend(nodes)
    onnx.checker.check_model(model)
    onnx.save(model,out/f.name)
    print(f.name,f.stat().st_size,(out/f.name).stat().st_size)

for i in range(5):
    for j in range(2):
        name=f'cmd{i}_{j}.wav'
        (out/name).write_bytes((Path('android/fixtures')/name).read_bytes())
