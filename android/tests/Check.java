package org.nirvor.assist;
import java.util.*;
import java.nio.*;
import java.nio.file.*;
import java.io.*;
class Check {
 static int n=0;
 static void ok(boolean c){n++;if(!c)throw new AssertionError("Check "+n);}
 static byte[] read(String name)throws Exception{return Files.readAllBytes(Paths.get("android/out/lite/"+name));}
 static short[] wav(String name)throws Exception{
    byte[] x=Files.readAllBytes(Paths.get("android/fixtures/"+name+".wav"));
    short[] s=new short[(x.length-44)/2];
    ByteBuffer.wrap(x,44,x.length-44).order(ByteOrder.LITTLE_ENDIAN).asShortBuffer().get(s);
    return s;
 }
 public static void main(String[] a)throws Exception{
    // Different vendor-specific planar and interleaved chroma layouts, including offsets.
    Random yuvRandom=new Random(224);
    for(int trial=0;trial<200;trial++){
        int w=2*(1+yuvRandom.nextInt(35)),h=2*(1+yuvRandom.nextInt(24));
        byte[] expected=new byte[w*h*3/2],actual=new byte[expected.length];
        yuvRandom.nextBytes(expected);
        for(int channel=0;channel<3;channel++){
            int width=channel==0?w:w/2, height=channel==0?h:h/2;
            int step=channel==0?1:2,offset=channel==0?0:w*h+2-channel;
            int pixel=channel==0?1:1+trial%2,row=width*pixel+yuvRandom.nextInt(20);
            int base=trial%7;
            ByteBuffer src=ByteBuffer.allocateDirect(base+(height-1)*row+(width-1)*pixel+1);
            for(int j=0;j<height;j++)for(int i=0;i<width;i++)
                src.put(base+j*row+i*pixel,expected[offset+step*(j*width+i)]);
            src.position(base);
            Yuv.copy(src,row,pixel,width,height,actual,offset,step);
            ok(src.position()==base);
        }
        ok(Arrays.equals(expected,actual));
    }
    try{Yuv.copy(ByteBuffer.allocate(2),4,1,4,2,new byte[8],0,1);ok(false);}
    catch(IllegalArgumentException e){ok(true);}
    Timing times=new Timing();
    for(int i=1;i<=200;i++)times.record(i);
    ok(times.size==120);ok(times.percentile(50)==140);ok(times.percentile(95)==194);
    times.reset();ok(times.size==0);
    String[] names=new String(read("labels.txt"),"UTF-8").split("\n");
    ok(names.length==89);
    String[] qs={"সামনে কি আছে","কোন জায়গা","আবার বলো","বন্ধ করো","কত দূরে","চেয়ার কোথায়","মানুষ আছে কি","ফোন কোথায়","জানি না","বই কোথায়","কুকুর আছে","আমার নাম কী"};
    int[] ans={0,1,2,3,4,156,100,167,-1,173,116,-1};
    for(int i=0;i<qs.length;i++){int got=Commands.intent(qs[i],names);if(got!=ans[i])System.out.println(qs[i]+" mismatch "+got);ok(got==ans[i]);}
    for(int d:new int[]{0,90,180,270}){
        Set<Integer> inds=new HashSet<>();
        for(int y=0;y<(d%180==0?6:8);y++)for(int x=0;x<(d%180==0?8:6);x++){
            int pos=Vision.index(x,y,8,6,d);ok(pos>=0&&pos<48);ok(inds.add(pos));
        }
    }
    Commands cmd=new Commands();
    for(int i=0;i<4;i++)cmd.refs[i]=Commands.features(wav("cmd"+i+"_0"));
    int right=0,wrong=0,abstain=0;
    for(int i=0;i<4;i++)for(int j=1;j<5;j++){
        int got=cmd.classify(wav("cmd"+i+"_"+j));
        if(got==i)right++;else if(got==-1)abstain++;else wrong++;
    }
    ok(cmd.classify(new short[40000])==-1);
    System.out.printf("Synthetic DTW correct=%d wrong=%d abstain=%d%n",right,wrong,abstain);
    int[] expected={0,0,-1,-1,-1,2,3,-1,-1,-1};
    int rejected=0;
    for(int i=0;i<10;i++){
        int prediction=cmd.classify(wav("test"+i));
        System.out.print(prediction+" ");
        if(prediction==-1)rejected++;
        ok(prediction==expected[i]);
    }
    ok(right==16 && wrong==0 && rejected==6);
    Random rng=new Random(34);
    int noisyOk=0,noisyError=0,noiseReject=0;
    for(int i=0;i<4;i++)for(int j=1;j<=4;j++)for(int gain:new int[]{25,50,75}){
        short[] x=wav("cmd"+i+"_"+j);
        short[] padded=new short[x.length+16000];
        for(int k=0;k<x.length;k++)padded[k+8000]=(short)(x[k]*gain/100+rng.nextGaussian()*15);
        int pred=cmd.classify(padded);
        if(pred==i)noisyOk++;else if(pred<0)noiseReject++;else noisyError++;
    }
    System.out.printf("%nGain/noise variants correct=%d wrong=%d abstain=%d%n",noisyOk,noisyError,noiseReject);
    System.out.println();
    try(Vision model=new Vision(read("detect.onnx"))){
        try{model.loadScene(new byte[0],new byte[4]);ok(false);}
        catch(IllegalArgumentException badVectors){ok(true);}
        Vision.Frame f=model.run(Files.readAllBytes(Paths.get("android/fixtures/cats.nv21")),640,480,0,0);
        ok(f.place<0&&!f.hits.isEmpty());
    }
    try(Vision model=new Vision(read("detect.onnx"),read("scene.onnx"),read("vectors.bin"))){
        byte[] im=Files.readAllBytes(Paths.get("android/fixtures/cats.nv21"));
        Vision.Frame f=model.run(im,640,480,0,100);
        Set<Integer> locations=new HashSet<>();
        for(Vision.Hit h:f.hits){System.out.println(h.id+" "+h.side+" "+h.confidence);if(h.id==15)locations.add(h.side);}
        ok(locations.contains(0)&&locations.contains(2));
        for(int i=1;i<=20;i++){
            Vision.Frame q=model.run(im,640,480,0,100+250*i);ok(q.hits.size()==f.hits.size());
        }
        ok(model.history.size()==4);
        byte[] black=new byte[im.length];Arrays.fill(black,(byte)128);Arrays.fill(black,0,640*480,(byte)16);
        Vision.Frame blank=model.run(black,640,480,90,10000);ok(blank.hits.isEmpty()&&blank.place<0);
        System.out.println("checks passed "+n);
    }
 }
}

