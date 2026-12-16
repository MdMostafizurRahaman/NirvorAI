from pathlib import Path
import json
def make_gallery():
    root=Path("Video-Preview")
    data=json.loads((root/"index.json").read_text())
    assert len(data)==405 and all((root/r["file"]).is_file() for r in data)
    files=[r["file"] for r in data]
    files.sort(key=lambda p:("v_BandMarching_g21_c06" not in p,p))
    template="""<!doctype html><html lang="bn"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>NirvorAI • Video library</title><style>
*{box-sizing:border-box}body{margin:0 auto;max-width:1050px;padding:4vw;background:#0c1920;color:#f8f9f9;font:17px system-ui}header{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap}b{color:#75e1c2}main{display:grid;grid-template-columns:2fr 1fr;gap:24px}video{width:100%;border-radius:13px;background:black;aspect-ratio:4/3}button,input,select{padding:12px;border:1px solid #44535b;border-radius:8px;background:#162933;color:white;font:inherit}button{cursor:pointer}button:hover,button[aria-current=true]{color:#06201e;background:#75e1c2}input,select{width:100%;margin-bottom:10px}#list{max-height:55vh;overflow:auto}#list button{width:100%;text-align:left;font-size:14px;margin-bottom:5px}p{overflow-wrap:anywhere}nav{display:flex;justify-content:space-between}@media(max-width:720px){main{grid-template-columns:1fr}}
</style><header><h2>Nirvor<b>AI</b></h2><span>Offline video library · 405 clips</span></header><main><section>
<video controls playsinline preload="metadata" aria-label="ভিডিও"></video><p id="title"></p><nav><button id="prev">← আগেরটি</button><button id="next">পরেরটি →</button></nav></section><aside><input id="q" placeholder="ভিডিও খুঁজুন" aria-label="ভিডিও খুঁজুন"><select aria-label="ডেটা ভাগ"><option value="">সব ভিডিও</option><option>train</option><option>val</option><option>test</option></select><div id="list"></div></aside></main>
<script>
const files=DATA,el=s=>document.querySelector(s),v=el('video'),list=el('#list');let filtered=files,index=0;
function choose(i){if(!filtered.length)return;index=(i+filtered.length)%filtered.length;v.src=filtered[index].split('/').map(encodeURIComponent).join('/');el('#title').textContent=filtered[index];list.querySelectorAll('button').forEach((b,j)=>b.setAttribute('aria-current',String(j===index)));list.children[index].scrollIntoView({block:'nearest'})}
function draw(){filtered=files.filter(f=>f.startsWith(el('select').value)&&f.toLowerCase().includes(el('#q').value.toLowerCase()));list.replaceChildren();filtered.forEach((f,i)=>{let b=document.createElement('button');b.textContent=f.split('/')[2];b.onclick=()=>choose(i);list.append(b)});if(filtered.length)choose(0);else{v.removeAttribute('src');v.load();el('#title').textContent='কোনো ভিডিও পাওয়া যায়নি'}}
el('#prev').onclick=()=>choose(index-1);el('#next').onclick=()=>choose(index+1);el('#q').oninput=draw;el('select').onchange=draw;draw()
</script></html>"""
    (root/"index.html").write_text(template.replace("=DATA,", "="+json.dumps(files)+","),encoding="utf8")
if __name__=="__main__":make_gallery()
