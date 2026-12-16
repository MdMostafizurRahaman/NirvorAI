package org.nirvor.assist;
import java.io.*;
import java.nio.file.*;
import java.util.*;
public class ReadAudit {
    static byte[] asset(String n)throws Exception{return Files.readAllBytes(Paths.get("android/out/lite/"+n));}
    public static void main(String[] args)throws Exception{
        try(PrintReader reader=new PrintReader(asset("textdet.onnx"),asset("textrec.onnx"),new String(asset("chartable.txt"),"UTF-8"));
            Vision vision=new Vision(asset("detect.onnx"),asset("scene.onnx"),asset("vectors.bin"))){
            vision.loadExtras(asset("extra.bin"));
            for(String word:PrintReader.spell("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ.-/ %+"))assert asset("voice/"+word+".wav").length>44;
            assert PrintReader.match(Arrays.asList("CAT"),Arrays.asList("CAR")).isEmpty();
            assert PrintReader.match(Arrays.asList("CAT"),Arrays.asList("CAT")).equals("CAT");
            DataInputStream in=new DataInputStream(System.in);
            while(true){
                int mode=in.read();if(mode<0)break;
                int w=in.readInt(),h=in.readInt(),rot=in.readInt();
                byte[] frame=new byte[w*h*3/2];in.readFully(frame);
                if(mode==2){
                    Vision.Frame f=vision.run(frame,w,h,rot,100);
                    System.out.println(f.hits.isEmpty()||f.hits.get(0).id<89?0:f.hits.get(0).id);
                }else System.out.println(String.join("|",reader.read(frame,w,h,rot,mode==1)));
            }
        }
    }
}
