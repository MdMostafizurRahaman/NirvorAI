package org.nirvor.assist;
import java.util.Arrays;
final class Timing {
    final long[] recent=new long[120];
    int size,next;
    void reset(){size=next=0;}
    void record(long ms){
        if(ms<0)return;
        recent[next]=ms;
        next=(next+1)%recent.length;
        size=Math.min(size+1,recent.length);
    }
    long percentile(int p){
        if(size==0||p<1||p>100)throw new IllegalArgumentException();
        long[] copy=Arrays.copyOf(recent,size);
        Arrays.sort(copy);
        return copy[(size*p+99)/100-1];
    }
}
