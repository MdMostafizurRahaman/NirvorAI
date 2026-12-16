package org.nirvor.assist;
import java.io.*;
import java.util.*;
class Audit {
    public static void main(String[] args)throws Exception{
        try(Vision model=new Vision(Check.read("detect.onnx"),Check.read("scene.onnx"),Check.read("vectors.bin"));
            DataInputStream stream=new DataInputStream(new BufferedInputStream(System.in))){
            model.adaptive=true;
            for(int i=0;i<128;i++){
                int w=stream.readInt(),h=stream.readInt();
                byte[] frame=new byte[w*h*3/2];stream.readFully(frame);
                // Repeat the same frame to exercise the two-observation confirmation rule.
                Vision.Frame first=model.run(frame,w,h,0,i*2000L);
                Vision.Frame last=model.run(frame,w,h,0,i*2000L+250);
                if(i%4==0){
                    Vision.Frame third=model.run(frame,w,h,0,i*2000L+450);
                    if(third.hits.size()!=last.hits.size())throw new AssertionError();
                }
                Set<Integer> found=new TreeSet<>();
                for(Vision.Hit a:last.hits)for(Vision.Hit b:first.hits)
                    if(a.id==b.id&&a.side==b.side)found.add(a.id);
                System.out.println(found.toString());
            }
            System.err.println("Full clip passes "+model.passes+" skipped "+model.skips);
        }
    }
}
