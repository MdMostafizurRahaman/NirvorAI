package org.nirvor.assist;
import java.util.*;

public class HandsTest {
    static short[] feed(HandsFree h,short[] x,double gain,int noise,double speed){
        Random r=new Random(322);
        short[] last=null;
        h.reset();
        for(int t=-10;t<35+x.length/speed/320;t++){
            short[] buf=new short[320];
            for(int i=0;i<320;i++){
                int k=(int)Math.floor((t*320+i)*speed);
                double v=(k>=0&&k<x.length?x[k]*gain:0)+r.nextGaussian()*noise;
                buf[i]=(short)Math.max(-32768,Math.min(32767,v));
            }
            short[] segment=h.push(buf);
            if(segment!=null)last=segment;
        }
        return last;
    }
    public static void main(String[] args)throws Exception{
        HandsFree h=new HandsFree();
        for(int i=0;i<5;i++)for(int j=0;j<2;j++)h.add(i,j,Check.read("cmd"+i+"_"+j+".wav"));
        for(int noise:new int[]{0,10,40,100,150})assert feed(h,new short[48000],1,noise,1)==null;
        for(double speed:new double[]{1,.9,1.1}){
            int ok=0,wrong=0,rejected=0;
            for(int i=0;i<5;i++)for(int j=2;j<5;j++)for(double gain:new double[]{1,.35,.12}){
                short[] seg=feed(h,Check.wav("cmd"+i+"_"+j),gain,gain==1?0:50,speed);
                int a=seg==null?-1:h.classify(seg);
                if(speed==1&&gain==1)assert h.classify(seg,true)==(i==4?5:i);
                if(a==(i==4?5:i))ok++;else if(a==-1)rejected++;else wrong++;
            }
            System.out.println("speed "+speed+" correct "+ok+" wrong "+wrong+" rejected "+rejected);
            assert wrong==0;
        }
        int echoes=0;
        for(java.io.File f:new java.io.File("android/out/lite/voice").listFiles()){
            byte[] wav=java.nio.file.Files.readAllBytes(f.toPath());
            short[] pcm=new short[(wav.length-44)/2];
            java.nio.ByteBuffer.wrap(wav,44,wav.length-44).order(java.nio.ByteOrder.LITTLE_ENDIAN).asShortBuffer().get(pcm);
            short[] seg=feed(h,pcm,.4,20,1);
            if(seg!=null&&h.classify(seg,true)!=-1){System.out.println("self-trigger "+f);echoes++;}
        }
        System.out.println("echo triggers "+echoes);assert echoes==0;
        for(int i=0;i<10;i++){
            short[] seg=feed(h,Check.wav("test"+i),1,0,1);
            System.out.print((seg==null?-1:h.classify(seg))+" ");
        }
        System.out.println();
    }
}
