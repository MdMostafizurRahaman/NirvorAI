package org.nirvor.assist;
import java.nio.ByteBuffer;

/** Copy YUV_420_888 planes without assuming contiguous rows or shared chroma buffers. */
final class Yuv {
    static void copy(ByteBuffer plane,int rowStride,int pixelStride,int width,int height,
                     byte[] dest,int offset,int step){
        ByteBuffer src=plane.duplicate();
        int origin=src.position();
        if(width<=0||height<=0||pixelStride<1||rowStride<(width-1)*pixelStride+1 ||
           src.remaining()<(height-1)*rowStride+(width-1)*pixelStride+1)
            throw new IllegalArgumentException("invalid plane");
        for(int y=0;y<height;y++){
            int base=origin+y*rowStride;
            if(step==1&&pixelStride==1){
                src.position(base);src.get(dest,offset,width);offset+=width;
            }else for(int x=0;x<width;x++){
                dest[offset]=src.get(base+x*pixelStride);
                offset+=step;
            }
        }
    }
}
