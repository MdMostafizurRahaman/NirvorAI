package org.nirvor.assist;
import java.util.*;

final class Narration {
    final Map<Integer,Long> heard=new HashMap<>();
    String lastText="";
    long next;
    void clear(){heard.clear();lastText="";next=0;}
    static boolean fresh(Vision.Frame a,Vision.Frame b,long now){
        return a!=null&&b!=null&&now-a.stamp<=1500&&a.stamp>b.stamp&&a.stamp-b.stamp<=1500;
    }
    static boolean matched(Vision.Hit h,Vision.Frame b){
        for(Vision.Hit old:b.hits)if(old.id==h.id&&old.side==h.side)return true;
        return false;
    }
    Vision.Hit pick(Vision.Frame a,Vision.Frame b,long now){
        if(now<next||!fresh(a,b,now))return null;
        heard.entrySet().removeIf(e->now-e.getValue()>6500);
        for(Vision.Hit h:a.hits)if(heard.containsKey(h.id))heard.put(h.id,now);
        for(Vision.Hit h:a.hits)if(!heard.containsKey(h.id)&&matched(h,b)){
            heard.put(h.id,now);next=now+2700;return h;
        }
        return null;
    }
}
