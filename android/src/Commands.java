package org.nirvor.assist;
import java.util.*;
import java.text.Normalizer;

// Speaker-dependent short commands. No audio or features persisted by the app.
final class Commands {
    static final int UNKNOWN=-1,OBJECTS=0,PLACE=1,REPEAT=2,STOP=3,DISTANCE=4,READ=5,TARGET=100;
    static String clean(String raw){
        return Normalizer.normalize(raw,Normalizer.Form.NFC).replaceAll("[?।!,]"," ").trim().replaceAll("\\s+"," ");
    }
    static int intent(String text,String[] labels){
        String q=clean(text);
        if(q.contains("থাম")||q.contains("বন্ধ"))return STOP;
        if(q.contains("দূর")||q.contains("মিটার"))return DISTANCE;
        if(q.contains("আবার")||q.contains("পুনরায়"))return REPEAT;
        if(q.contains("দেখা যাচ্ছে না")||q.contains("নেই"))return UNKNOWN;
        if(q.contains("জায়গা")||q.contains("স্থান")||q.contains("কোথায় আছি"))return PLACE;
        if(q.contains("চেয়ার"))return TARGET+56;
        if(q.contains("লোক")||q.contains("ব্যক্তি"))return TARGET;
        if(q.contains("ফোন"))return TARGET+67;
        if(q.contains("লেখা")||q.contains("লেবেল")||q.contains("কী লেখা"))return READ;
        if(labels.length>89&&(q.contains("জামা")||q.contains("কাপড়")||q.contains("শার্ট")))return TARGET+89;
        int id=-1;
        for(int i=0;i<labels.length;i++){
            if(i>=80&&i<89)continue;
            String word=clean(labels[i]);
            if((" "+q+" ").contains(" "+word+" ")||q.contains(word+"টা")||q.contains(word+"টি")){
                if(id!=-1)return UNKNOWN;
                id=TARGET+i;
            }
        }
        if(id!=-1)return id;
        if(q.contains("সামনে")||q.contains("কি আছে")||q.contains("কী আছে")||q.contains("কি দেখ")||q.contains("কী দেখ"))return OBJECTS;
        return UNKNOWN;
    }

    // 16 kHz, 25 ms window / 10 ms hop. 24 triangular mel filters and 12 cepstra.
    static final int N=512,B=24;
    static final double[] win=new double[400];
    static final int[] bands=new int[B+2];
    static {
        for(int i=0;i<400;i++)win[i]=.54-.46*Math.cos(2*Math.PI*i/399);
        for(int i=0;i<B+2;i++)bands[i]=(int)Math.round(700*(Math.pow(1+7600./700,i/(B+1.))-1)*N/16000);
    }
    static void fft(double[] re,double[] im){
        for(int i=1,j=0;i<N;i++){
            int bit=N/2;while((j&bit)!=0){j^=bit;bit>>=1;}j^=bit;
            if(i<j){double t=re[i];re[i]=re[j];re[j]=t;}
        }
        for(int step=2;step<=N;step*=2){
            double a=Math.cos(-2*Math.PI/step),b=Math.sin(-2*Math.PI/step);
            for(int start=0;start<N;start+=step){
                double x=1,y=0;
                for(int i=start;i<start+step/2;i++){
                    int j=i+step/2;
                    double u=x*re[j]-y*im[j],v=y*re[j]+x*im[j];
                    re[j]=re[i]-u;im[j]=im[i]-v;re[i]+=u;im[i]+=v;
                    double z=x*a-y*b;y=x*b+y*a;x=z;
                }
            }
        }
    }
    static float[][] features(short[] pcm){
        int len=1+(pcm.length-400)/160;
        if(len<20)return null;
        double[] energy=new double[len];double peak=0;
        for(int t=0;t<len;t++){
            for(int j=0;j<400;j++){double s=pcm[t*160+j];energy[t]+=s*s;}
            peak=Math.max(peak,energy[t]);
        }
        if(peak<400*100*100)return null;
        int first=0,last=len-1;
        while(energy[first]<peak*.006)first++;
        while(energy[last]<peak*.006)last--;
        if(last-first<16)return null;
        float[][] out=new float[last-first+1][12];
        for(int t=first;t<=last;t++){
            double[] r=new double[N],im=new double[N],mel=new double[B];
            for(int j=0;j<400;j++){
                int k=160*t+j;
                r[j]=win[j]*(pcm[k]-(k>0?.97*pcm[k-1]:0));
            }
            fft(r,im);
            for(int k=0;k<=N/2;k++)r[k]=r[k]*r[k]+im[k]*im[k];
            for(int j=0;j<B;j++){
                double sum=1;
                for(int k=bands[j];k<bands[j+1];k++)sum+=r[k]*(k-bands[j])/(bands[j+1]-bands[j]);
                for(int k=bands[j+1];k<bands[j+2];k++)sum+=r[k]*(bands[j+2]-k)/(bands[j+2]-bands[j+1]);
                mel[j]=Math.log(sum);
            }
            for(int c=1;c<=12;c++)for(int j=0;j<B;j++)out[t-first][c-1]+=mel[j]*Math.cos(Math.PI*c*(j+.5)/B);
        }
        for(int c=0;c<12;c++){
            float mu=0;for(float[] f:out)mu+=f[c]/out.length;
            for(float[] f:out)f[c]-=mu;
        }
        return out;
    }
    static double distance(float[][] a,float[][] b){
        if(a==null||b==null||Math.max(a.length,b.length)>Math.min(a.length,b.length)*2.2)return Double.POSITIVE_INFINITY;
        double[] prev=new double[b.length+1];
        Arrays.fill(prev,Double.POSITIVE_INFINITY);prev[0]=0;
        for(float[] frame:a){
            double[] row=new double[b.length+1];row[0]=Double.POSITIVE_INFINITY;
            for(int j=1;j<=b.length;j++){
                double cost=0;
                for(int k=0;k<frame.length;k++){
                    double delta=frame[k]-b[j-1][k];cost+=delta*delta;
                }
                row[j]=Math.sqrt(cost/12)+Math.min(prev[j-1],Math.min(prev[j],row[j-1]));
            }
            prev=row;
        }
        return prev[b.length]/(a.length+b.length);
    }
    final float[][][] refs=new float[4][][];
    int classify(short[] pcm){
        float[][] f=features(pcm);if(f==null)return UNKNOWN;
        double best=Double.POSITIVE_INFINITY,next=best;int index=-1;
        for(int i=0;i<refs.length;i++){
            if(refs[i]==null)return UNKNOWN;
            double d=distance(f,refs[i]);
            if(d<best){next=best;best=d;index=i;}else if(d<next)next=d;
        }
        return best<3.5 && best<.78*next ? index : UNKNOWN;
    }
}
