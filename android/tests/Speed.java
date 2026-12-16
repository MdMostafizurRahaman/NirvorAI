package org.nirvor.assist;
import java.util.*;
import java.io.*;
class Speed {
    public static void main(String[] args)throws Exception{
        try(Vision v=new Vision(Check.read("detect.onnx"),Check.read("scene.onnx"),Check.read("vectors.bin"))){
            v.loadExtras(Check.read("extra.bin"));
            DataInputStream input=new DataInputStream(System.in);
            long[][] times=new long[2][100];int changed=0;
            for(int i=0;i<10;i++){
                int w=input.readInt(),h=input.readInt();
                byte[] data=new byte[w*h*3/2];input.readFully(data);
                if(i==0)for(int k=0;k<5;k++)v.run(data,w,h,0,k*160);
                int[] place=new int[10];
                for(int k=0;k<2;k++){
                    int mode=(k+i)%2;v.adaptive=mode==1;v.reset();
                    for(int j=0;j<10;j++){
                        long start=System.nanoTime();
                        Vision.Frame result=v.run(data,w,h,0,j*160);
                        times[mode][i*10+j]=System.nanoTime()-start;
                        if(k==0)place[j]=result.place;else if(place[j]!=result.place)changed++;
                    }
                }
            }
            for(int mode=0;mode<2;mode++){
                long[] t=times[mode];Arrays.sort(t);
                System.out.println("adaptive="+mode+" p50_ms="+t[49]/1e6+" p95_ms="+t[94]/1e6);
            }
            System.out.println("skips="+v.skips+"/100 place disagreements="+changed);
        }
    }
}
