package org.nirvor.assist;
import java.util.*;

public class NarrationTest {
    static Vision.Frame frame(long t,Vision.Hit... hits){
        return new Vision.Frame(t,Arrays.asList(hits),-1,0);
    }
    public static void main(String[] args){
        String[] labels=new String[97];
        assert Commands.intent("লেখা পড়ো",labels)==Commands.READ;
        assert Commands.intent("জামা আছে",labels)==Commands.TARGET+89;
        Narration n=new Narration();
        for(int i=0;i<97;i++){
            if(i>=80&&i<89)continue;
            Vision.Hit h=new Vision.Hit(i,i>=89?-1:1,1);
            Vision.Hit moved=new Vision.Hit(i,0,1);
            Vision.Hit other=new Vision.Hit((i+1)%80,2,1);
            n.clear();
            assert n.pick(frame(500,h),null,500)==null;
            assert n.pick(frame(500,h),frame(100,moved),500)==null;
            assert n.pick(frame(500,h),frame(100,h),2100)==null;
            assert n.pick(frame(2300,h),frame(100,h),2300)==null;
            assert n.pick(frame(2300,h),frame(2100,h),2400)==h;
            assert n.pick(frame(2500,other),frame(2400,other),2500)==null;
            assert n.pick(frame(5500,h,other),frame(5300,h,other),5500)==other;
            assert n.pick(frame(9000,h),frame(8800,h),9000)==null;
            assert n.pick(frame(16000,h),frame(15800,h),16000)==h;
        }
        System.out.println("88 classes x 9 narration checks passed");
    }
}
