"""Owner visual panel only. Source frames remain immutable."""
import cv2
import numpy as np
def panel(raw,overlay,run_id,header):
    if raw.shape!=overlay.shape or raw.ndim!=3 or raw.shape[2]!=3:raise ValueError('frame shape')
    h,w,_=raw.shape
    canvas=np.zeros((h+72,w*2,3),dtype=np.uint8)
    canvas[72:,:w]=raw;canvas[72:,w:]=overlay
    cv2.putText(canvas,'ACTUAL GZ_CUBE_OVERLAY  RUN '+run_id,(8,21),cv2.FONT_HERSHEY_SIMPLEX,.52,(255,255,255),1)
    cv2.putText(canvas,f'{header[2]}  {header[0]}.{header[1]:09d}',(8,43),cv2.FONT_HERSHEY_SIMPLEX,.52,(255,255,255),1)
    cv2.putText(canvas,'RAW',(8,65),cv2.FONT_HERSHEY_SIMPLEX,.5,(255,255,255),1)
    cv2.putText(canvas,'OVERLAY',(w+8,65),cv2.FONT_HERSHEY_SIMPLEX,.5,(255,255,255),1)
    return canvas
