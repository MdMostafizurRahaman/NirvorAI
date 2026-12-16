package org.nirvor.assist;

import android.Manifest;
import android.app.*;
import android.content.*;
import android.content.pm.PackageManager;
import android.graphics.*;
import android.hardware.Camera;
import android.media.*;
import android.media.audiofx.AcousticEchoCanceler;
import android.os.*;
import android.view.*;
import android.widget.*;
import java.util.*;
import java.util.concurrent.*;

@SuppressWarnings("deprecation")
public final class Main extends Activity implements SurfaceHolder.Callback {
    static final String[] SIDE={"বামে","মাঝে","ডানে"}, AUDIO={"left","center","right"};
    final ExecutorService visionWorker=Executors.newSingleThreadExecutor(),voiceWorker=Executors.newSingleThreadExecutor();
    final Timing times=new Timing();
    final Handler ui=new Handler(Looper.getMainLooper());
    volatile boolean visible,closed;
    boolean ready,requested,surfaceReady,busy;
    int epoch;
    long submitted,painted;
    String[] labels,lastWords;
    String lastMessage;
    long lastSpoken,spokenAt;
    Vision model;
    Vision.Frame latest,previous;
    Speaker speaker;
    Camera camera;
    RearCamera modern;
    boolean fallbackPending,sceneReady,sceneFailed;
    long legacyStamp;
    String modelStatus="মডেল প্রস্তুত হচ্ছে…";
    SurfaceView surface;
    TextView status,answer,objects;
    int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
    TextView text(String s,int size,int color){
        TextView v=new TextView(this);v.setText(s);v.setTextSize(size);v.setTextColor(color);
        v.setPadding(dp(4),dp(4),dp(4),dp(4));return v;
    }
    FrameLayout root;
    boolean asked,permissionPending,paused,micRunning;
    volatile int micEpoch;
    volatile boolean listening,decoding;
    LocalSpeech local;
    int modelEpoch=-1;
    void screen(){
        root=new FrameLayout(this);
        root.setBackgroundColor(Color.BLACK);
        surface=new SurfaceView(this);surface.getHolder().addCallback(this);
        root.addView(surface,new FrameLayout.LayoutParams(-1,-1,Gravity.CENTER));
        LinearLayout overlay=new LinearLayout(this);
        overlay.setOrientation(LinearLayout.VERTICAL);
        overlay.setBackgroundColor(0xb0081015);
        overlay.setPadding(dp(16),dp(10),dp(16),dp(24));
        status=text("প্রস্তুত হচ্ছে…",14,0xff81efd0);
        objects=text("",20,Color.WHITE);
        answer=text("",18,0xffffe3ae);
        for(TextView v:new TextView[]{status,objects,answer}){
            v.setMaxLines(3);overlay.addView(v);
        }
        root.addView(overlay,new FrameLayout.LayoutParams(-1,-2,Gravity.BOTTOM));
        root.setContentDescription("ক্যামেরা। আবার শুনতে বা চালু করতে দুইবার চাপুন।");
        root.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);
        root.setOnClickListener(v->describe());
        GestureDetector taps=new GestureDetector(this,new GestureDetector.SimpleOnGestureListener(){
            public boolean onDown(MotionEvent e){return true;}
            public boolean onDoubleTap(MotionEvent e){return root.performClick();}
        });
        root.setOnTouchListener((v,event)->{taps.onTouchEvent(event);return true;});
        setContentView(root);
    }
    @Override public void onWindowFocusChanged(boolean focus){
        super.onWindowFocusChanged(focus);
        if(focus)getWindow().getDecorView().setSystemUiVisibility(
            View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY|View.SYSTEM_UI_FLAG_FULLSCREEN|
            View.SYSTEM_UI_FLAG_HIDE_NAVIGATION|View.SYSTEM_UI_FLAG_LAYOUT_STABLE|
            View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN|View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
    }
    void describe(){
        if(!requested||!active()){
            paused=false;asked=false;begin();return;
        }
        if(!micRunning&&permitted(Manifest.permission.RECORD_AUDIO))startMic();
        if(decoding&&local!=null){local.cancel();decoding=false;}
        respond(Commands.OBJECTS);
    }
    void begin(){
        if(!visible||closed||paused||permissionPending)return;
        boolean cameraOK=permitted(Manifest.permission.CAMERA);
        boolean micOK=permitted(Manifest.permission.RECORD_AUDIO);
        if(!asked&&(!cameraOK||!micOK)){
            asked=permissionPending=true;
            requestPermissions(new String[]{Manifest.permission.CAMERA,Manifest.permission.RECORD_AUDIO},10);
            return;
        }
        if(!cameraOK){say("সেটিংসে ক্যামেরার অনুমতি দিন। তারপর দুবার চাপুন।","camfail");return;}
        requested=true;open();
        if(micOK)startMic();
        else say("মাইকের অনুমতি নেই। ক্যামেরা চলবে।","micfail");
    }
    @Override public void onRequestPermissionsResult(int request,String[] perms,int[] results){
        super.onRequestPermissionsResult(request,perms,results);
        permissionPending=false;begin();
    }
    void stopMic(){
        micEpoch++;micRunning=false;listening=decoding=false;
        if(local!=null){local.close();local=null;}
    }
    void command(int id,short[] samples,int action){
        if(id!=micEpoch)return;
        status.setText("অফলাইন ০.৪ · মাইক চালু");
        listening=false;
        if(samples==null)return;
        if(action!=Commands.UNKNOWN||local==null||!local.available()){
            respond(action);return;
        }
        decoding=true;status.setText("প্রশ্ন বুঝছি…");
        local.recognize(samples,words->{
            if(id!=micEpoch)return;
            decoding=false;
            status.setText(words==null||words.isEmpty()?"অফলাইন ০.৪ · মাইক চালু":"শুনেছি · "+words);
            respond(words==null?Commands.UNKNOWN:Commands.intent(words,labels));
        });
    }
    void startMic(){
        if(micRunning||!visible||!requested)return;
        micRunning=true;
        if(Build.VERSION.SDK_INT>=33){local=new LocalSpeech(this);local.prepare();}
        int id=++micEpoch;
        voiceWorker.execute(()->{
            AudioRecord rec=null;
            AcousticEchoCanceler echo=null;
            try{
                HandsFree ears=new HandsFree();
                for(int i=0;i<5;i++)for(int j=0;j<2;j++)
                    ears.add(i,j,Speaker.read(getAssets(),"cmd"+i+"_"+j+".wav"));
                if(id!=micEpoch)return;
                int channel=AudioFormat.CHANNEL_IN_MONO,format=AudioFormat.ENCODING_PCM_16BIT;
                int min=AudioRecord.getMinBufferSize(16000,channel,format);
                rec=new AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION,16000,channel,format,Math.max(8192,2*min));
                boolean duplex=false;
                try{
                    if(AcousticEchoCanceler.isAvailable()){
                        echo=AcousticEchoCanceler.create(rec.getAudioSessionId());
                        if(echo!=null){echo.setEnabled(true);duplex=echo.getEnabled();}
                    }
                }catch(RuntimeException unavailable){duplex=false;}
                rec.startRecording();
                if(rec.getRecordingState()!=AudioRecord.RECORDSTATE_RECORDING)throw new IllegalStateException();
                short[] samples=new short[HandsFree.BLOCK];
                long echoUntil=0,cooldown=0;boolean overlap=false;
                while(visible&&id==micEpoch){
                    int n=rec.read(samples,0,samples.length,AudioRecord.READ_BLOCKING);
                    if(n<=0)throw new IllegalStateException();
                    if(id!=micEpoch)break;
                    if(n<samples.length)Arrays.fill(samples,n,samples.length,(short)0);
                    long now=SystemClock.elapsedRealtime();
                    if(speaker.active())echoUntil=now+220;
                    if(decoding||now<cooldown||(!duplex&&now<echoUntil)){
                        ears.reset();overlap=false;listening=false;continue;
                    }
                    boolean was=ears.speaking();
                    short[] speech=ears.push(samples);
                    listening=ears.speaking()||speech!=null;
                    if(listening&&now<echoUntil)overlap=true;
                    if(!was&&listening&&!overlap)runOnUiThread(()->{if(id==micEpoch)status.setText("শুনছি…");});
                    if(was&&!ears.speaking()){
                        int action=speech==null?Commands.UNKNOWN:ears.classify(speech,overlap);
                        // During playback never route a possible echo to open-ended speech.
                        if(overlap&&action==Commands.UNKNOWN){
                            listening=false;
                            runOnUiThread(()->{if(id==micEpoch)status.setText("অফলাইন ০.৪ · মাইক চালু");});
                        }else runOnUiThread(()->command(id,speech,action));
                        overlap=false;
                        cooldown=SystemClock.elapsedRealtime()+280;
                    }
                }
            }catch(Exception e){
                runOnUiThread(()->{
                    if(id!=micEpoch)return;
                    stopMic();status.setText("মাইক বন্ধ · MIC-1");say("মাইক চালু হয়নি। আবার চেষ্টা করতে দুবার চাপুন।","micfail");
                });
            }finally{if(echo!=null)echo.release();if(rec!=null)rec.release();}
        });
    }
    @Override public void onCreate(Bundle bundle){
        super.onCreate(bundle);
        speaker=new Speaker(getAssets());
        try{labels=(new String(Speaker.read(getAssets(),"labels.txt"),"UTF-8").trim()+"\n"+
            new String(Speaker.read(getAssets(),"extra.txt"),"UTF-8")).split("\\r?\\n");}
        catch(Exception e){throw new IllegalStateException(e);}
        screen();
        visionWorker.execute(()->{
            try{
                model=new Vision(Speaker.read(getAssets(),"detect.onnx"));model.adaptive=true;
                runOnUiThread(()->{if(!closed){ready=true;modelStatus="বস্তু শনাক্তকরণ প্রস্তুত";
                    if(!requested&&times.size==0)objects.setText(modelStatus);}});
            }catch(Exception|OutOfMemoryError|LinkageError e){
                android.util.Log.e("Nirvor","Object model failed",e);
                runOnUiThread(()->{modelStatus="বস্তু শনাক্তকরণ ব্যর্থ · AI-1 "+e.getClass().getSimpleName();objects.setText(modelStatus);});
                return;
            }
            if(closed)return;
            try{
                model.loadScene(Speaker.read(getAssets(),"scene.onnx"),Speaker.read(getAssets(),"vectors.bin"));
                model.loadExtras(Speaker.read(getAssets(),"extra.bin"));
                runOnUiThread(()->sceneReady=true);
            }catch(Exception|OutOfMemoryError|LinkageError e){
                android.util.Log.e("Nirvor","Place model failed",e);
                runOnUiThread(()->sceneFailed=true);
            }
        });
    }
    final ExecutorService readerWorker=Executors.newSingleThreadExecutor();
    final Narration narration=new Narration();
    PrintReader reader;
    boolean reading,manual,readerFailed;
    long nextRead,lastRead;
    int attempts,scanId;
    List<String> prior=Collections.emptyList();

    void resetRead(){
        scanId++;manual=false;prior=Collections.emptyList();attempts=0;nextRead=0;
    }
    void readNow(){
        resetRead();
        if(!active()){say("ক্যামেরা প্রস্তুত হচ্ছে","wait");return;}
        if(readerFailed){say("লেখা পড়ার মডেল চালু হয়নি · OCR-1","none");return;}
        manual=true;
        say("ইংরেজি লেখা আলোতে সোজা করে ধরুন।","scan");
        int id=scanId;
        ui.postDelayed(()->{if(id==scanId&&manual)unclear();},12000);
    }
    void unclear(){
        resetRead();say("পড়তে পারিনি। আলো বাড়িয়ে লেখাটি আরও বড় করে দেখান।","unclear");
    }
    void announce(Vision.Frame frame){
        if(manual||decoding||listening||speaker.active())return;
        long now=SystemClock.elapsedRealtime();
        Vision.Hit h=narration.pick(frame,previous,now);
        if(h==null){
            if(previous!=null&&frame.hits.isEmpty()&&frame.place>=0&&frame.place==previous.place&&now>=narration.next&&Narration.fresh(frame,previous,now)){
                Long seen=narration.heard.put(frame.place,now);
                if(seen==null||now-seen>6500)remember("সম্ভবত "+labels[frame.place],new String[]{"maybe","obj"+frame.place});
            }
            return;
        }
        String label="সম্ভবত "+(h.side<0?"":SIDE[h.side]+" ")+labels[h.id];
        String[] clips=h.side<0?new String[]{"maybe","obj"+h.id}:new String[]{"maybe",AUDIO[h.side],"obj"+h.id};
        remember(label,clips);
    }
    void remember(String message,String[] words){
        lastSpoken=SystemClock.elapsedRealtime();lastWords=words;lastMessage=message;
        say(message,words);
    }
    void scan(byte[] bytes,int w,int h,int rot,long stamp){
        if(reading||readerFailed||decoding||listening||stamp<nextRead)return;
        if(!manual&&speaker.active())return;
        reading=true;
        int id=scanId;
        boolean fine=manual;
        readerWorker.execute(()->{
            List<String> result=null;
            try{
                if(reader==null)reader=new PrintReader(Speaker.read(getAssets(),"textdet.onnx"),
                    Speaker.read(getAssets(),"textrec.onnx"),new String(Speaker.read(getAssets(),"chartable.txt"),"UTF-8"));
                result=reader.read(bytes,w,h,rot,fine);
            }catch(Exception|LinkageError|OutOfMemoryError e){android.util.Log.e("Nirvor","OCR",e);}
            List<String> lines=result;
            runOnUiThread(()->{
                reading=false;
                if(closed||id!=scanId||decoding||listening)return;
                if(lines==null){
                    readerFailed=true;resetRead();say("লেখা পড়া যায়নি · OCR-1","none");return;
                }
                long now=SystemClock.elapsedRealtime();
                nextRead=now+(fine?100:lines.isEmpty()?1250:450);
                if(stamp-lastRead>5500)prior=Collections.emptyList();
                lastRead=stamp;
                String s=PrintReader.match(prior,lines);
                prior=lines;
                if(now-stamp>4000||s.isEmpty()){
                    if(fine&&++attempts>=4)unclear();
                    if(lines.isEmpty())narration.lastText="";
                    return;
                }
                if(!fine&&(speaker.active()||s.equals(narration.lastText)))return;
                manual=false;narration.lastText=s;
                remember("লেখার অংশ · "+s+"\nভুল হতে পারে। ওষুধ বা ডোজ যাচাইয়ের জন্য ব্যবহার করবেন না।",PrintReader.spell(s));
            });
        });
    }
    void say(String message,String... words){
        narration.next=SystemClock.elapsedRealtime()+2700;
        spokenAt=SystemClock.elapsedRealtime();answer.setText(message);speaker.speak(words);
    }
    boolean active(){return camera!=null||modern!=null;}
    boolean permitted(String permission){return checkSelfPermission(permission)==PackageManager.PERMISSION_GRANTED;}
    void sizePreview(int w,int h,int rot){
        float ratio=rot%180==0?(float)w/h:(float)h/w;
        int width=root.getWidth(),height=root.getHeight();
        if(width<=0||height<=0)return;
        surface.setLayoutParams(new FrameLayout.LayoutParams(Math.max(width,Math.round(height*ratio)),
            Math.max(height,Math.round(width/ratio)),Gravity.CENTER));
    }
    void started(String api){
        times.reset();submitted=painted=0;

        answer.setText("");
        if(!listening&&!speaker.active())speaker.speak("awake");
        status.setText("অফলাইন ০.৪ · "+api+(micRunning?" · মাইক চালু":" · মাইক বন্ধ"));
        objects.setText(ready?"ছবি বিশ্লেষণ হচ্ছে…":modelStatus);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    }
    boolean wantsFrame(long now){return ready&&!busy&&now-submitted>=130;}
    void analyze(byte[] bytes,int w,int h,int rot,long now,int ticket){
        submitted=now;busy=true;
        scan(bytes,w,h,rot,now);
        visionWorker.execute(()->{
            Vision.Frame result=null;
            try{if(ticket!=modelEpoch){model.reset();modelEpoch=ticket;}result=model.run(bytes,w,h,rot,now);}catch(Exception|LinkageError|OutOfMemoryError e){
                android.util.Log.e("Nirvor","inference",e);
            }
            Vision.Frame frame=result;
            runOnUiThread(()->{
                busy=false;
                if(ticket!=epoch||closed)return;
                previous=latest;latest=frame;
                if(frame==null){objects.setText("ছবি বিশ্লেষণ ব্যর্থ · AI-2");return;}
                announce(frame);
                times.record(SystemClock.elapsedRealtime()-now);
                if(now-painted>180){
                    painted=now;
                    if(!speaker.active()&&!manual&&SystemClock.elapsedRealtime()-spokenAt>4000)answer.setText("");
                    StringBuilder label=new StringBuilder();
                    for(Vision.Hit hit:frame.hits){
                        if(label.length()>0)label.append("  ·  ");
                        if(hit.side>=0)label.append(SIDE[hit.side]).append(" ");
                        label.append(labels[hit.id]);
                        if(label.length()>48)break;
                    }
                    if(label.length()==0)label.append("স্পষ্ট বস্তু পাইনি");
                    if(frame.place>=0)label.append("  ·  ").append(labels[frame.place]);
                    objects.setText(label+"  •  "+(SystemClock.elapsedRealtime()-now)+" ms"+
                        (times.size<20?"":"  ·  p95 "+times.percentile(95)+" ms"));
                }
            });
        });
    }
    void open(){
        if(closed||!requested||!visible||active()||fallbackPending)return;
        if(!permitted(Manifest.permission.CAMERA)){requested=false;stopMic();return;}
        if(!surfaceReady||!surface.getHolder().getSurface().isValid()){
            status.setText("ক্যামেরার পর্দা প্রস্তুত হচ্ছে…");
            int waitEpoch=epoch;
            ui.postDelayed(()->{
                if(waitEpoch==epoch&&visible&&requested&&!active()&&!fallbackPending){
                    if(surface.getHolder().getSurface().isValid()){surfaceReady=true;open();}
                    else failCamera("preview-surface");
                }
            },2000);
            return;
        }
        status.setText("পেছনের ক্যামেরা খুলছি…");
        int ticket=++epoch;
        modern=new RearCamera(new RearCamera.Sink(){
            public void size(int w,int h,int r){sizePreview(w,h,r);}
            public void started(){Main.this.started("Camera2");}
            public boolean wants(long now){return ticket==epoch&&wantsFrame(now);}
            public void frame(byte[] data,int w,int h,int r,long now){analyze(data,w,h,r,now,ticket);}
            public void failed(String reason){
                if(ticket!=epoch)return;
                closeCamera();
                int serial=epoch;
                fallbackPending=true;
                status.setText("বিকল্প ক্যামেরা খুলছি · "+reason);

                surface.getHolder().setSizeFromLayout();
                ui.postDelayed(()->{
                    if(serial!=epoch)return;
                    fallbackPending=false;
                    if(visible&&surfaceReady&&requested&&!closed)legacy(reason);
                },450);
            }
        });
        modern.start(this,surface.getHolder(),getWindowManager().getDefaultDisplay().getRotation()*90);
    }
    void legacy(String reason){
        try{
            int id=-1;Camera.CameraInfo info=new Camera.CameraInfo();
            for(int i=0;i<Camera.getNumberOfCameras();i++){
                Camera.getCameraInfo(i,info);
                if(info.facing==Camera.CameraInfo.CAMERA_FACING_BACK){id=i;break;}
            }
            if(id<0)throw new IllegalStateException();
            Camera c=Camera.open(id);camera=c;
            int rot=(info.orientation-getWindowManager().getDefaultDisplay().getRotation()*90+360)%360;
            c.setDisplayOrientation(rot);
            Camera.Parameters p=c.getParameters();
            try{
                Camera.Size size=Collections.min(p.getSupportedPreviewSizes(),Comparator.comparingInt(
                    s->Math.abs(s.width-1280)+Math.abs(s.height-720)));
                p.setPreviewSize(size.width,size.height);p.setPreviewFormat(ImageFormat.NV21);
                if(p.getSupportedFocusModes()!=null&&p.getSupportedFocusModes().contains(Camera.Parameters.FOCUS_MODE_CONTINUOUS_PICTURE))
                    p.setFocusMode(Camera.Parameters.FOCUS_MODE_CONTINUOUS_PICTURE);
                c.setParameters(p);
            }catch(RuntimeException unsupported){android.util.Log.w("Nirvor","Using default camera size");}
            Camera.Parameters actual=c.getParameters();
            Camera.Size size=actual.getPreviewSize();
            int w=size.width,h=size.height;
            sizePreview(w,h,rot);
            c.setPreviewDisplay(surface.getHolder());
            int ticket=++epoch;
            legacyStamp=0;
            c.setErrorCallback((code,src)->{if(ticket==epoch)failCamera(reason+"/C1-"+code);});
            c.setPreviewCallback((bytes,src)->{
                if(camera!=src||ticket!=epoch||bytes==null)return;
                long now=SystemClock.elapsedRealtime();
                if(legacyStamp==0)started("Camera1");
                legacyStamp=now;
                if(actual.getPreviewFormat()!=ImageFormat.NV21){objects.setText("অসমর্থিত ফ্রেম · C1-format");return;}
                if(wantsFrame(now))analyze(bytes,w,h,rot,now,ticket);
            });
            c.startPreview();
            ui.postDelayed(()->{if(ticket==epoch&&legacyStamp==0)failCamera(reason+"/C1-timeout");},4500);
        }catch(Exception e){failCamera(reason+"/C1-"+e.getClass().getSimpleName());}
    }
    void failCamera(String code){
        requested=false;stopMic();closeCamera();
        status.setText("ক্যামেরা খোলা যায়নি · "+code);
        say("ক্যামেরা খুলতে দুবার চাপুন","camfail");
    }
    void closeCamera(){
        resetRead();narration.clear();speaker.stop();
        epoch++;previous=latest=null;lastWords=null;fallbackPending=false;
        if(modern!=null){modern.close();modern=null;}
        Camera c=camera;camera=null;
        if(c!=null){try{c.setPreviewCallback(null);c.stopPreview();}catch(RuntimeException ignored){}c.release();}
        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        status.setText("ক্যামেরা বন্ধ");objects.setText("");answer.setText("");
    }
    @Override public void surfaceCreated(SurfaceHolder h){surfaceReady=true;open();}
    @Override public void surfaceChanged(SurfaceHolder h,int f,int w,int height){open();}
    @Override public void surfaceDestroyed(SurfaceHolder h){surfaceReady=false;closeCamera();}
    @Override protected void onResume(){super.onResume();visible=true;begin();}
    @Override protected void onPause(){visible=false;requested=false;stopMic();speaker.stop();closeCamera();super.onPause();}
    @Override protected void onDestroy(){closed=true;speaker.close();voiceWorker.shutdownNow();
        visionWorker.execute(()->{try{if(model!=null)model.close();}catch(Exception ignored){}});
        readerWorker.execute(()->{try{if(reader!=null)reader.close();}catch(Exception ignored){}});
        readerWorker.shutdown();
        visionWorker.shutdown();super.onDestroy();}
    void respond(int action){
        resetRead();
        if(action==Commands.READ){readNow();return;}
        if(action==Commands.STOP){paused=true;requested=false;stopMic();closeCamera();say("বিরতি · চালু করতে দুবার চাপুন","paused");return;}
        boolean fallback=action==Commands.UNKNOWN;
        if(action==Commands.DISTANCE){say("দূরত্ব জানা নেই","distance");return;}
        long now=SystemClock.elapsedRealtime();
        if(action==Commands.REPEAT){
            if(lastWords!=null&&now-lastSpoken<30000)say("আগের উত্তর · "+lastMessage,lastWords);
            else say("আগের ফল পুরোনো। আবার প্রশ্ন করুন।","stale");
            return;
        }
        lastWords=null;
        if(!active()){say("ক্যামেরা প্রস্তুত হচ্ছে","wait");return;}
        if(!ready){say(modelStatus,"wait");return;}
        if(action==Commands.PLACE&&!sceneReady){say(sceneFailed?"জায়গার মডেল চালু হয়নি · AI-3":"জায়গার মডেল প্রস্তুত হচ্ছে","wait");return;}
        if(!Narration.fresh(latest,previous,now)){
            say("নতুন ছবি দরকার। একটু অপেক্ষা করুন।","wait");return;}
        ArrayList<String> sounds=new ArrayList<>();if(fallback)sounds.add("fallback");sounds.add("maybe");
        StringBuilder sentence=new StringBuilder();
        if(action==Commands.PLACE){
            if(latest.place>=0&&latest.place==previous.place){
                sentence.append(labels[latest.place]);sounds.add("obj"+latest.place);
            }
        }else{
            int count=0;
            for(Vision.Hit hit:latest.hits){
                if(action>=100&&action-100!=hit.id)continue;
                if(!Narration.matched(hit,previous))continue;
                if(count>0)sentence.append("। ");
                if(hit.side>=0){sentence.append(SIDE[hit.side]).append(" ");sounds.add(AUDIO[hit.side]);}
                sentence.append(labels[hit.id]);sounds.add("obj"+hit.id);
                if(++count==2)break;
            }
        }
        if(sentence.length()==0&&action==Commands.OBJECTS){readNow();return;}
        if(sentence.length()==0){say("নিশ্চিতভাবে শনাক্ত করতে পারিনি।","none");return;}
        lastWords=sounds.toArray(new String[0]);lastMessage=(fallback?"প্রশ্ন বুঝিনি। ":"")+"সম্ভবত "+sentence;lastSpoken=now;
        say(lastMessage,lastWords);
    }
}
