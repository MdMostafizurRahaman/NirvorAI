package org.nirvor.assist;
import java.nio.*;
import java.util.*;
import ai.onnxruntime.*;

final class Vision implements AutoCloseable {
    static final int W=416, P=W*W, C=256;
    final OrtEnvironment env=OrtEnvironment.getEnvironment();
    final OrtSession detector;
    OrtSession scene;
    final float[] labels=new float[9*512];
    final float[] x=new float[3*P], crop=new float[3*C*C];
    final ArrayDeque<float[]> history=new ArrayDeque<>();
    float[] previous;
    long last=-1;
    boolean adaptive;
    int passes,skips;
    Hit previousTop;
    int lastExtra;
    Frame lastScene;
    final byte[] grid=new byte[256];
    void reset(){
        previousTop=null;lastScene=null;lastExtra=0;last=-1;history.clear();
    }
    // Cheap check against the most recent actual multimodal pass, never a chain of cached crops.
    boolean reuse(byte[] data,int w,int h,long stamp,List<Hit> hits){
        Hit top=hits.isEmpty()?null:hits.get(0);
        boolean strong=top!=null&&previousTop!=null&&top.id==previousTop.id&&top.side==previousTop.side
            &&top.confidence>=.70f&&previousTop.confidence>=.70f;
        previousTop=top;
        int delta=0;
        for(int i=0;i<256;i++){
            int idx=((i/16*2+1)*h/32)*w+(i%16*2+1)*w/32;
            delta+=Math.abs((data[idx]&255)-(grid[i]&255));
        }
        if(strong&&lastExtra==0&&lastScene!=null&&history.size()>=2&&stamp>last&&stamp-last<600&&delta<256*8)
            return true;
        for(int i=0;i<256;i++)grid[i]=data[((i/16*2+1)*h/32)*w+(i%16*2+1)*w/32];
        return false;
    }
    static final class Hit {
        final int id,side;
        final float confidence;
        Hit(int i,int s,float p){id=i;side=s;confidence=p;}
    }
    static final class Frame {
        final long stamp;
        final List<Hit> hits;
        final int place;
        final float margin;
        Frame(long t,List<Hit> h,int p,float m){stamp=t;hits=h;place=p;margin=m;}
    }
    Vision(byte[] det)throws OrtException{ detector=session(det); }
    Vision(byte[] det,byte[] clip,byte[] vectors)throws OrtException{
        this(det);loadScene(clip,vectors);
    }
    private OrtSession session(byte[] graph)throws OrtException{
        try(OrtSession.SessionOptions opts=new OrtSession.SessionOptions()){
            opts.setIntraOpNumThreads(2);
            opts.setInterOpNumThreads(1);
            return env.createSession(graph,opts);
        }
    }
    void loadScene(byte[] clip,byte[] vectors)throws OrtException{
        if(vectors.length!=labels.length*4)throw new IllegalArgumentException("Prompt matrix");
        ByteBuffer.wrap(vectors).order(ByteOrder.LITTLE_ENDIAN).asFloatBuffer().get(labels);
        scene=session(clip);
    }
    float[] prompts;
    int[] groups;
    void loadExtras(byte[] data){
        if(data.length%2049!=0)throw new IllegalArgumentException("extra prompts");
        ByteBuffer buffer=ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN);
        groups=new int[data.length/2049];
        prompts=new float[groups.length*512];
        for(int i=0;i<groups.length;i++){
            groups[i]=buffer.get()&255;
            for(int k=0;k<512;k++)prompts[i*512+k]=buffer.getFloat();
        }
    }
    int extra(float[] emb){
        float[] best=new float[97];
        int id=0;
        for(int i=0;i<groups.length;i++){
            int j=groups[i];
            best[j]=Math.max(best[j],dot(prompts,emb,i*512));
            if(best[j]>best[id])id=j;
        }
        float other=0;
        for(int i=0;i<best.length;i++)if(i!=id)other=Math.max(other,best[i]);
        return best[id]>=.22f&&best[id]-other>=.018f?id:0;
    }
    // Rear camera, NV21. Map upright letterboxed pixels to the unrotated preview.
    static int index(int u,int v,int w,int h,int rot){
        if(rot==90)return (h-1-u)*w+v;
        if(rot==180)return (h-1-v)*w+w-1-u;
        if(rot==270)return u*w+w-1-v;
        if(rot!=0)throw new IllegalArgumentException("rotation");
        return v*w+u;
    }
    static int clamp(int c){return Math.max(0,Math.min(255,c));}
    Frame run(byte[] data,int w,int h,int rot,long stamp) throws OrtException {
        if(w<2||h<2||(w|h)%2!=0||data.length<w*h*3/2)throw new IllegalArgumentException("NV21");
        int uw=rot%180==0?w:h, uh=rot%180==0?h:w;
        int a=uw*W/Math.max(uw,uh), b=uh*W/Math.max(uw,uh);
        Arrays.fill(x,114);
        for(int i=0;i<b;i++)for(int j=0;j<a;j++){
            int pt=index(j*uw/a,i*uh/b,w,h,rot);
            int uv=w*h+(pt/w/2)*w+(pt%w/2)*2;
            int y=298*Math.max(0,(data[pt]&255)-16),v=(data[uv]&255)-128,u=(data[uv+1]&255)-128;
            int k=i*W+j;
            x[k]=clamp((y+516*u+128)>>8);
            x[P+k]=clamp((y-100*u-208*v+128)>>8);
            x[2*P+k]=clamp((y+409*v+128)>>8);
        }
        List<Hit> hits;
        try(OnnxTensor in=OnnxTensor.createTensor(env,FloatBuffer.wrap(x),new long[]{1,3,W,W});
            OrtSession.Result out=detector.run(Collections.singletonMap(detector.getInputNames().iterator().next(),in))){
            hits=decode(((OnnxTensor)out.get(0)).getFloatBuffer(),a,b);
        }
        if(scene==null)return new Frame(stamp,hits,-1,0);
        if(adaptive&&reuse(data,w,h,stamp,hits)){
            skips++;return new Frame(stamp,hits,lastScene.place,lastScene.margin);
        }
        passes++;
        int side=Math.min(a,b);
        for(int i=0;i<C;i++)for(int j=0;j<C;j++){
            int k=((b-side)/2+i*side/C)*W+(a-side)/2+j*side/C;
            for(int q=0;q<3;q++)crop[q*C*C+i*C+j]=x[(2-q)*P+k]/255f;
        }
        float[] emb;
        try(OnnxTensor in=OnnxTensor.createTensor(env,FloatBuffer.wrap(crop),new long[]{1,3,C,C});
            OrtSession.Result out=scene.run(Collections.singletonMap("pixel_values",in))){
            emb=((float[][])out.get(0).getValue())[0];
        }
        normalize(emb);
        if(groups!=null){
            int id=extra(emb);lastExtra=id;
            // Whole crop classification has no bounding box or direction.
            if(id>0)hits.add(0,new Hit(id,-1,Float.NaN));
        }
        if(last<0||stamp-last>750||stamp<=last||dot(previous,emb,0)<.73f)history.clear();
        previous=emb;last=stamp;
        history.add(emb);
        if(history.size()>4)history.remove();
        float[] mean=new float[512];
        for(float[] v:history)for(int i=0;i<512;i++)mean[i]+=v[i];
        normalize(mean);
        float best=-2,second=-2;int place=-1;
        for(int i=0;i<9;i++){
            float s=dot(labels,mean,i*512);
            if(s>best){second=best;best=s;place=i;}else if(s>second)second=s;
        }
        if(history.size()<2||place==8||best<.21f||best-second<.03f)place=-1;
        return lastScene=new Frame(stamp,hits,place<0?-1:80+place,best-second);
    }
    static float dot(float[] a,float[] b,int offset){
        float sum=0;for(int i=0;i<b.length;i++)sum+=a[offset+i]*b[i];return sum;
    }
    static void normalize(float[] a){
        float n=(float)Math.sqrt(Math.max(1e-12,dot(a,a,0)));for(int i=0;i<a.length;i++)a[i]/=n;
    }
    // Top candidate per class and horizontal third. Never estimate object counts.
    static List<Hit> decode(FloatBuffer buf,int a,int b){
        if(buf.remaining()!=3549*85)throw new IllegalArgumentException("YOLOX output shape");
        float[] top=new float[240];
        int base=0;
        for(int stride:new int[]{8,16,32}){
            int g=W/stride;
            for(int i=0;i<g*g;i++,base+=85){
                float object=buf.get(base+4);
                if(object<.45f)continue;
                int cls=0;
                for(int c=1;c<80;c++)if(buf.get(base+5+c)>buf.get(base+5+cls))cls=c;
                float score=object*buf.get(base+5+cls);
                float cx=(buf.get(base)+i%g)*stride,cy=(buf.get(base+1)+i/g)*stride;
                if(score<.45f||cx<0||cx>=a||cy<0||cy>=b)continue;
                int id=cls*3+Math.min(2,(int)(3*cx/a));
                top[id]=Math.max(top[id],score);
            }
        }
        List<Hit> list=new ArrayList<>();
        for(int i=0;i<top.length;i++)if(top[i]>=.45f)list.add(new Hit(i/3,i%3,top[i]));
        Collections.sort(list,(l,r)->Float.compare(r.confidence,l.confidence));
        return list;
    }
    public void close()throws OrtException{detector.close();if(scene!=null)scene.close();}
}
