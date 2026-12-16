package org.nirvor.assist;
import java.nio.*;
import java.util.*;

// 20 ms mono frames. Keep 120 ms of leading audio, finish after 320 ms of quiet.
final class HandsFree {
    static final int BLOCK=320;
    final short[] ring=new short[6*BLOCK],phrase=new short[16000*3];
    int pos,len,quiet,above;
    double floor=65;
    boolean speaking(){return len>0;}
    void reset(){pos=len=quiet=above=0;Arrays.fill(ring,(short)0);}
    short[] push(short[] data){
        double energy=0;
        for(short v:data)energy+=(double)v*v;
        double rms=Math.sqrt(energy/BLOCK);
        boolean loud=rms>Math.max(180,Math.min(2200,3.4*floor));
        if(!speaking()){
            System.arraycopy(data,0,ring,pos,BLOCK);
            pos=(pos+BLOCK)%ring.length;
            if(!loud){floor=.96*floor+.04*rms;above=0;return null;}
            if(++above<3)return null;
            System.arraycopy(ring,pos,phrase,0,ring.length-pos);
            System.arraycopy(ring,0,phrase,ring.length-pos,pos);
            len=ring.length;
            return null;
        }
        System.arraycopy(data,0,phrase,len,BLOCK);len+=BLOCK;
        quiet=loud?0:quiet+1;
        if(quiet<16&&len<phrase.length)return null;
        short[] out=len-quiet*BLOCK>=4800?Arrays.copyOf(phrase,len):null;
        reset();return out;
    }
    final float[][][][] refs=new float[5][2][][];
    void add(int i,int j,byte[] wav){
        ShortBuffer buf=ByteBuffer.wrap(wav,44,wav.length-44).order(ByteOrder.LITTLE_ENDIAN).asShortBuffer();
        short[] pcm=new short[buf.remaining()];buf.get(pcm);
        refs[i][j]=Commands.features(pcm);
    }
    int classify(short[] pcm){return classify(pcm,false);}
    int classify(short[] pcm,boolean overlap){
        float[][] input=Commands.features(pcm);
        double best=Double.POSITIVE_INFINITY,next=best;
        int winner=-1;
        for(int i=0;i<refs.length;i++){
            double score=Math.min(Commands.distance(input,refs[i][0]),Commands.distance(input,refs[i][1]));
            if(score<best){next=best;best=score;winner=i;}else if(score<next)next=score;
        }
        if(!Double.isFinite(next))return Commands.UNKNOWN;
        if(overlap&&(best>2.8||best>=.60*next))return Commands.UNKNOWN;
        if(best>4.1||!(best<next*.86))return Commands.UNKNOWN;
        return winner==4?Commands.READ:winner;
    }
}
