package org.nirvor.assist;

import android.content.*;
import android.os.*;
import android.speech.*;
import java.util.*;
import java.io.*;
import java.nio.*;
import java.util.function.Consumer;

// Optional API 33+ second pass over the same short utterance, via an in-memory pipe.
// Never use the default/network recognizer or start a permanent recognizer loop.
final class LocalSpeech {
    private final Context ctx;
    private final Handler main=new Handler(Looper.getMainLooper());
    private SpeechRecognizer engine;
    private ParcelFileDescriptor input,output;
    private String language;
    private int generation;
    LocalSpeech(Context c){ctx=c;}
    private Intent intent(String lang){
        return new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
            .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            .putExtra(RecognizerIntent.EXTRA_LANGUAGE,lang)
            .putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE,true);
    }
    void prepare(){
        try{
            if(!SpeechRecognizer.isOnDeviceRecognitionAvailable(ctx))return;
            engine=SpeechRecognizer.createOnDeviceSpeechRecognizer(ctx);
            engine.checkRecognitionSupport(intent("bn-BD"),ctx.getMainExecutor(),new RecognitionSupportCallback(){
                public void onSupportResult(RecognitionSupport support){
                    for(String lang:support.getInstalledOnDeviceLanguages())
                        if("bn".equals(Locale.forLanguageTag(lang).getLanguage())){language=lang;break;}
                }
                public void onError(int error){}
            });
        }catch(RuntimeException ignored){close();}
    }
    boolean available(){return language!=null&&engine!=null;}
    void cancel(){
        generation++;
        try{if(engine!=null)engine.cancel();}catch(RuntimeException ignored){}
        for(ParcelFileDescriptor fd:new ParcelFileDescriptor[]{input,output})if(fd!=null)
            try{fd.close();}catch(IOException ignored){}
        input=output=null;
    }
    void close(){
        cancel();
        try{if(engine!=null)engine.destroy();}catch(RuntimeException ignored){}
        engine=null;
    }
    void recognize(short[] samples,Consumer<String> callback){
        int token=++generation;
        Consumer<String> done=text->{
            if(token!=generation)return;
            if(text==null)language=null;
            cancel();callback.accept(text);
        };
        try{
            ParcelFileDescriptor[] pipe=ParcelFileDescriptor.createPipe();
            input=pipe[0];output=pipe[1];
            engine.setRecognitionListener(new RecognitionListener(){
                public void onReadyForSpeech(Bundle b){}
                public void onBeginningOfSpeech(){}
                public void onRmsChanged(float v){}
                public void onBufferReceived(byte[] b){}
                public void onEndOfSpeech(){}
                public void onPartialResults(Bundle b){}
                public void onEvent(int i,Bundle b){}
                public void onError(int code){done.accept(code==SpeechRecognizer.ERROR_NO_MATCH?"":null);}
                public void onResults(Bundle b){
                    ArrayList<String> words=b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
                    done.accept(words==null||words.isEmpty()?"":words.get(0));
                }
            });
            engine.startListening(intent(language).putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE,input)
                .putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE_CHANNEL_COUNT,1)
                .putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE_ENCODING,android.media.AudioFormat.ENCODING_PCM_16BIT)
                .putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE_SAMPLING_RATE,16000));
            new Thread(()->{
                try(OutputStream stream=new ParcelFileDescriptor.AutoCloseOutputStream(pipe[1])){
                    ByteBuffer data=ByteBuffer.allocate(samples.length*2).order(ByteOrder.LITTLE_ENDIAN);
                    data.asShortBuffer().put(samples);stream.write(data.array());
                }catch(IOException ignored){}
            },"speech-input").start();
            main.postDelayed(()->done.accept(null),1400);
        }catch(Exception e){done.accept(null);}
    }
}
