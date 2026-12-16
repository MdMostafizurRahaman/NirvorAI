package org.nirvor.assist;
import java.util.*;
class Distances {
 public static void main(String[] args)throws Exception{
    Locale.setDefault(Locale.US);
    Commands c=new Commands();
    for(int i=0;i<4;i++)c.refs[i]=Commands.features(Check.wav("cmd"+i+"_0"));
    for(int i=0;i<26;i++){
        String name=i<10?"test"+i:"cmd"+(i-10)/4+"_"+(1+(i-10)%4);
        short[] pcm=Check.wav(name);
        float[][] x=Commands.features(pcm);
        double[] scores=new double[4];for(int j=0;j<4;j++)scores[j]=Commands.distance(x,c.refs[j]);
        Arrays.sort(scores);
        System.out.printf("%s %d %.3f %.3f%n",name,c.classify(pcm),scores[0],scores[0]/scores[1]);
    }
 }
}
