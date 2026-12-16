package org.nirvor.assist;
import android.content.res.AssetManager;
import android.media.*;
import java.io.*;
import java.nio.*;
import java.util.*;
import java.util.concurrent.*;

final class Speaker {
    final AssetManager assets;
    final ExecutorService worker=Executors.newSingleThreadExecutor();
    volatile int generation,playing;
    boolean active(){return playing==generation&&generation!=0;}
    Speaker(AssetManager a){assets=a;}
    static byte[] read(AssetManager a,String name)throws IOException{
        try(android.content.res.AssetFileDescriptor fd=a.openFd(name);
            DataInputStream in=new DataInputStream(fd.createInputStream())){
            byte[] bytes=new byte[(int)fd.getLength()];
            in.readFully(bytes);return bytes;
        }catch(FileNotFoundException compressed){
            try(InputStream in=a.open(name);ByteArrayOutputStream b=new ByteArrayOutputStream()){
                byte[] block=new byte[32768];int n;while((n=in.read(block))>0)b.write(block,0,n);
                return b.toByteArray();
            }
        }
    }
    void stop(){generation++;}
    void speak(String... files){
        int ticket=++generation;playing=ticket;
        worker.execute(()->{
            AudioTrack track=null;
            try{
                int min=AudioTrack.getMinBufferSize(16000,AudioFormat.CHANNEL_OUT_MONO,AudioFormat.ENCODING_PCM_16BIT);
                track=new AudioTrack.Builder().setAudioAttributes(new AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build())
                    .setAudioFormat(new AudioFormat.Builder().setSampleRate(16000).setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                    .setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build()).setBufferSizeInBytes(Math.max(min,4096)).build();
                track.play();
                int samples=0;
                for(String f:files){
                    if(ticket!=generation)return;
                    byte[] buf=read(assets,"voice/"+f+".wav");
                    for(int i=44;i<buf.length&&ticket==generation;){
                        int n=track.write(buf,i,Math.min(1024,buf.length-i));
                        if(n<=0)return;
                        i+=n;samples+=n/2;
                    }
                }
                for(int k=0;k<150&&ticket==generation&&track.getPlaybackHeadPosition()<samples;k++)Thread.sleep(10);
            }catch(Exception e){android.util.Log.w("Nirvor","Audio playback unavailable");}
            finally{if(playing==ticket)playing=0;if(track!=null){track.release();}}
        });
    }
    void close(){stop();worker.shutdownNow();}
}
