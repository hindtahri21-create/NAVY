import numpy as np,cv2,json,sys
from dn import denoise
N=int(sys.argv[1]);MX=dict(ceil=1.6,lamp=1.6,sky=4.)
for g,m in MX.items():
    a=np.load(f'/tmp/map/{g}.npy');a=np.nan_to_num(a);a=np.minimum(a,m*3);b=denoise(a);b=np.where(b>0,b,a);print(g,a.mean(),b.mean())
    e=np.sqrt(np.clip(b/m,0,1));cv2.imwrite(f'/home/claude/navy/docs/office/map/light_{g}.webp',(e[::-1,:,::-1]*255+.5).astype('u1'),[cv2.IMWRITE_WEBP_QUALITY,90])
