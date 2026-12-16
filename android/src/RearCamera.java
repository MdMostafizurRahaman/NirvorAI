package org.nirvor.assist;
import android.content.Context;
import android.graphics.ImageFormat;
import android.hardware.camera2.*;
import android.hardware.camera2.params.StreamConfigurationMap;
import android.media.Image;
import android.media.ImageReader;
import android.os.*;
import android.util.Size;
import android.view.*;
import java.util.*;

@SuppressWarnings("deprecation")
final class RearCamera {
    interface Sink {
        void size(int w,int h,int rotation);
        void started();
        boolean wants(long now);
        void frame(byte[] nv,int w,int h,int rotation,long time);
        void failed(String reason);
    }
    private final Handler ui=new Handler(Looper.getMainLooper());
    private final Sink sink;
    private CameraDevice device;
    private CameraCaptureSession session;
    private ImageReader reader;
    private boolean closed,received;
    private long last;
    RearCamera(Sink s){sink=s;}
    void start(Context ctx,SurfaceHolder holder,int display){
        try{
            CameraManager mgr=ctx.getSystemService(CameraManager.class);
            for(String id:mgr.getCameraIdList()){
                CameraCharacteristics info=mgr.getCameraCharacteristics(id);
                if(!Integer.valueOf(CameraCharacteristics.LENS_FACING_BACK).equals(info.get(CameraCharacteristics.LENS_FACING)))continue;
                StreamConfigurationMap map=info.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP);
                if(map==null)continue;
                Size[] yuv=map.getOutputSizes(ImageFormat.YUV_420_888);
                Size[] preview=map.getOutputSizes(SurfaceHolder.class);
                if(yuv==null||preview==null)continue;
                List<Size> both=new ArrayList<>(Arrays.asList(yuv));
                both.retainAll(Arrays.asList(preview));
                if(both.isEmpty())continue;
                Size size=Collections.min(both,Comparator.comparingInt(s->Math.abs(s.getWidth()-1280)+Math.abs(s.getHeight()-720)));
                int w=size.getWidth(),h=size.getHeight();
                int rot=(info.get(CameraCharacteristics.SENSOR_ORIENTATION)-display+360)%360;
                sink.size(w,h,rot);
                holder.setFixedSize(w,h);
                reader=ImageReader.newInstance(w,h,ImageFormat.YUV_420_888,3);
                reader.setOnImageAvailableListener(r->image(r,rot),ui);
                mgr.openCamera(id,new CameraDevice.StateCallback(){
                    public void onOpened(CameraDevice d){
                        if(closed){d.close();return;}
                        device=d;
                        try{
                            Surface surface=holder.getSurface();
                            if(!surface.isValid()){fail("C2-surface");return;}
                            CaptureRequest.Builder req=d.createCaptureRequest(CameraDevice.TEMPLATE_PREVIEW);
                            int[] modes=info.get(CameraCharacteristics.CONTROL_AF_AVAILABLE_MODES);
                            if(modes!=null)for(int mode:modes)if(mode==CaptureRequest.CONTROL_AF_MODE_CONTINUOUS_PICTURE)
                                req.set(CaptureRequest.CONTROL_AF_MODE,mode);
                            req.addTarget(surface);req.addTarget(reader.getSurface());
                            d.createCaptureSession(Arrays.asList(surface,reader.getSurface()),new CameraCaptureSession.StateCallback(){
                                public void onConfigured(CameraCaptureSession s){
                                    if(closed){s.close();return;}
                                    session=s;
                                    try{s.setRepeatingRequest(req.build(),null,ui);}
                                    catch(Exception e){fail("C2-repeat-"+e.getClass().getSimpleName());}
                                }
                                public void onConfigureFailed(CameraCaptureSession s){fail("C2-config");}
                            },ui);
                        }catch(Exception e){fail("C2-session-"+e.getClass().getSimpleName());}
                    }
                    public void onDisconnected(CameraDevice d){d.close();fail("C2-disconnected");}
                    public void onError(CameraDevice d,int error){d.close();fail("C2-error-"+error);}
                },ui);
                ui.postDelayed(this::check,4500);return;
            }
            fail("C2-no-stream");
        }catch(Exception e){fail("C2-open-"+e.getClass().getSimpleName());}
    }
    private void check(){
        if(closed)return;
        if(!received||SystemClock.elapsedRealtime()-last>3500)fail("C2-no-frames");
        else ui.postDelayed(this::check,3500);
    }
    private void image(ImageReader src,int rot){
        if(closed)return;
        try(Image im=src.acquireLatestImage()){
            if(im==null)return;
            last=SystemClock.elapsedRealtime();
            if(!received){received=true;sink.started();}
            if(!sink.wants(last))return;
            int w=im.getWidth(),h=im.getHeight();
            Image.Plane[] planes=im.getPlanes();
            byte[] nv=new byte[w*h*3/2];
            for(int i=0;i<3;i++){
                Image.Plane p=planes[i];
                Yuv.copy(p.getBuffer(),p.getRowStride(),p.getPixelStride(),i==0?w:w/2,i==0?h:h/2,
                         nv,i==0?0:w*h+(2-i),i==0?1:2);
            }
            sink.frame(nv,w,h,rot,last);
        }catch(RuntimeException e){fail("C2-YUV-"+e.getClass().getSimpleName());}
    }
    private void fail(String reason){
        if(closed)return;
        close();sink.failed(reason);
    }
    void close(){
        if(closed)return;
        closed=true;
        if(session!=null)session.close();
        if(device!=null)device.close();
        if(reader!=null)reader.close();
    }
}
