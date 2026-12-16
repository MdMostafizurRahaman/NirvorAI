package org.nirvor.assist;
import ai.onnxruntime.*;
import java.nio.*;
import java.util.*;

// PP-OCRv4 mobile, upright Latin print. Use full-resolution Y for recognition.
final class PrintReader implements AutoCloseable {
    final OrtEnvironment env=OrtEnvironment.getEnvironment();
    final OrtSession det,rec;
    final String chars;
    PrintReader(byte[] d,byte[] r,String table)throws OrtException{
        if(table.length()!=96)throw new IllegalArgumentException("alphabet");
        chars="_"+table;
        try(OrtSession.SessionOptions o=new OrtSession.SessionOptions()){
            o.setIntraOpNumThreads(1);
            det=env.createSession(d,o);
            try{rec=env.createSession(r,o);}catch(OrtException e){det.close();throw e;}
        }
    }
    float[] infer(OrtSession s,float[] x,int w,int h)throws OrtException{
        try(OnnxTensor t=OnnxTensor.createTensor(env,FloatBuffer.wrap(x),new long[]{1,3,h,w});
            OrtSession.Result result=s.run(Collections.singletonMap(s.getInputNames().iterator().next(),t))){
            FloatBuffer b=((OnnxTensor)result.get(0)).getFloatBuffer();
            float[] y=new float[b.remaining()];b.get(y);return y;
        }
    }
    static class Box{
        int l,t,r,b;
        Box(int x,int y){l=r=x;t=b=y;}
        int height(){return b-t+1;}
        int width(){return r-l+1;}
    }
    static List<Box> boxes(float[] p,int w,int h){
        List<Box> list=new ArrayList<>();
        int[] queue=new int[w*h];
        for(int i=0;i<w*h;i++){
            if(p[i]<.35f)continue;
            Box b=new Box(i%w,i/w);
            int n=1;queue[0]=i;float total=p[i];p[i]=0;
            for(int k=0;k<n;k++){
                int x=queue[k]%w,y=queue[k]/w;
                b.l=Math.min(b.l,x);b.r=Math.max(b.r,x);
                b.t=Math.min(b.t,y);b.b=Math.max(b.b,y);
                for(int v=Math.max(0,y-1);v<=Math.min(h-1,y+1);v++)
                    for(int u=Math.max(0,x-1);u<=Math.min(w-1,x+1);u++){
                        int j=v*w+u;
                        if(p[j]>=.35f){queue[n++]=j;total+=p[j];p[j]=0;}
                    }
            }
            if(n>=15&&total/n>.63f&&b.height()>=4&&b.width()>=b.height()&&b.width()<=32*b.height())list.add(b);
        }
        list.sort((a,b)->Integer.compare(b.height(),a.height()));
        return list;
    }
    String decode(float[] scores,boolean fine){
        StringBuilder text=new StringBuilder();
        int last=0;float sum=0;
        for(int i=0;i<scores.length;i+=97){
            int k=0;
            for(int j=1;j<97;j++)if(scores[i+j]>scores[i+k])k=j;
            if(k>0&&k!=last){
                if(scores[i+k]<.60f)return "";
                sum+=scores[i+k];text.append(chars.charAt(k));
            }
            last=k;
        }
        String s=text.toString().trim().toUpperCase(Locale.US);
        if(fine&&s.matches("[A-Z0-9]{2}")&&sum>=.985f*text.length())return s;
        return sum>=.91f*text.length()&&s.matches("[A-Z0-9 .%+/\\-]{3,36}")&&s.replaceAll("[^A-Z0-9]","").length()>=3?s:"";
    }
    List<String> read(byte[] y,int w,int h,int rot,boolean fine)throws OrtException{
        int a=rot%180==0?w:h,b=rot%180==0?h:w;
        int edge=Math.min(fine?960:640,Math.max(a,b));
        int W=32*Math.max(1,Math.round(edge*(float)a/Math.max(a,b)/32));
        int H=32*Math.max(1,Math.round(edge*(float)b/Math.max(a,b)/32));
        int n=W*H;float[] x=new float[3*n];
        for(int i=0;i<H;i++)for(int j=0;j<W;j++){
            float v=((y[Vision.index(j*a/W,i*b/H,w,h,rot)]&255)-16)/219f;
            int k=i*W+j;
            x[k]=(v-.485f)/.229f;x[n+k]=(v-.456f)/.224f;x[2*n+k]=(v-.406f)/.225f;
        }
        List<String> lines=new ArrayList<>();
        int tries=0;
        for(Box box:boxes(infer(det,x,W,H),W,H)){
            if(++tries>(fine?8:4))break;
            int pad=Math.max(3,Math.round(box.height()*.65f));
            int l=Math.max(0,box.l-pad)*a/W,t=Math.max(0,box.t-pad)*b/H;
            int rw=Math.min(W,box.r+1+pad)*a/W-l,rh=Math.min(H,box.b+1+pad)*b/H-t;
            int width=Math.min(640,Math.max(1,48*rw/rh)),stride=Math.max(320,(width+31)/32*32);
            float[] crop=new float[3*48*stride];
            for(int i=0;i<48;i++)for(int j=0;j<width;j++){
                int pos=Vision.index(l+j*rw/width,t+i*rh/48,w,h,rot);
                float v=((y[pos]&255)-125.5f)/109.5f;
                int k=i*stride+j;
                crop[k]=crop[k+48*stride]=crop[k+96*stride]=v;
            }
            String s=decode(infer(rec,crop,stride,48),fine);
            if(!s.isEmpty()&&!lines.contains(s))lines.add(s);
        }
        return lines;
    }
    static String match(List<String> old,List<String> now){
        for(String s:now)if(old.contains(s))return s;
        return "";
    }
    static String[] spell(String s){
        ArrayList<String> audio=new ArrayList<>();
        audio.add("letters");
        for(char c:s.toCharArray()){
            int k="0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ.-/ %+".indexOf(c);
            if(k<0)throw new IllegalArgumentException("unreadable symbol");
            audio.add("char"+k);
        }
        return audio.toArray(new String[0]);
    }
    public void close()throws OrtException{det.close();rec.close();}
}
