import oidn,numpy as np
def denoise(a):
    a=np.ascontiguousarray(a.astype('f4'));o=np.zeros_like(a);d=oidn.NewDevice();oidn.CommitDevice(d);f=oidn.NewFilter(d,'RTLightmap');h,w,_=a.shape;oidn.SetSharedFilterImage(f,'color',a,oidn.FORMAT_FLOAT3,w,h);oidn.SetSharedFilterImage(f,'output',o,oidn.FORMAT_FLOAT3,w,h);oidn.CommitFilter(f);oidn.ExecuteFilter(f);oidn.ReleaseFilter(f);oidn.ReleaseDevice(d);return o
