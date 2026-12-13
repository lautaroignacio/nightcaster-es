import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageOps
import os
FD=os.path.join(os.path.dirname(os.path.abspath(__file__)),"fonts")+os.sep
def erase(im, box, thr=22, dil=2, med=25):
    arr=np.array(im.convert("RGB"))
    x0,y0,x1,y1=box
    reg=arr[y0:y1,x0:x1].copy()
    k=med if med%2 else med+1
    pad=cv2.copyMakeBorder(reg,k,k,k,k,cv2.BORDER_REFLECT)
    bg=cv2.medianBlur(pad,k)[k:-k,k:-k]
    diff=np.abs(reg.astype(int)-bg.astype(int)).sum(2)
    mask=(diff>thr).astype(np.uint8)*255
    mask=cv2.dilate(mask,np.ones((2*dil+1,2*dil+1),np.uint8))
    out=cv2.inpaint(reg,mask,4,cv2.INPAINT_TELEA)
    # grano: mismo nivel de ruido que el fondo vecino, solo donde se pintó
    res=(reg.astype(float)-cv2.GaussianBlur(reg,(0,0),1.5).astype(float))
    keep=mask==0
    sd=res[keep].std(axis=0) if keep.sum()>20 else np.array([2.0,2.0,2.0])
    rng=np.random.default_rng(7)
    nz=rng.normal(0,1,out.shape[:2])[...,None]*sd[None,None,:]
    m3=(cv2.dilate(mask,np.ones((3,3),np.uint8))>0)[...,None]
    out=np.clip(np.where(m3,out.astype(float)+nz,out.astype(float)),0,255).astype(np.uint8)
    arr[y0:y1,x0:x1]=out
    r=Image.fromarray(arr)
    if im.mode=="RGBA": r=r.convert("RGBA"); r.putalpha(im.getchannel("A"))
    return r, mask
def text_layer(text, font_path, size, ss=4, outline=0, caps_first=None):
    f=ImageFont.truetype(font_path,size*ss)
    l,t,r,b=f.getbbox(text)
    w,h=r-l+2*(outline*ss+2), b-t+2*(outline*ss+2)
    return f,(l,t,r,b),(w,h)
def fit_size(text, font_path, maxw, maxh, lo=6, hi=80):
    best=lo
    for s in range(lo,hi):
        f=ImageFont.truetype(font_path,s)
        l,t,r,b=f.getbbox(text)
        if (r-l)<=maxw and (b-t)<=maxh: best=s
        else: break
    return best
def render_text(text, font_path, size, color, outline=0, outline_color=(0,0,0), grad=None, ss=4, stroke=0.0):
    f=ImageFont.truetype(font_path,int(size*ss))
    l,t,r,b=f.getbbox(text)
    pad=(outline+2)*ss
    W,H=(r-l)+2*pad,(b-t)+2*pad
    mask=Image.new("L",(W,H),0)
    ImageDraw.Draw(mask).text((pad-l,pad-t),text,font=f,fill=255,stroke_width=int(stroke*ss),stroke_fill=255)
    rgba=Image.new("RGBA",(W,H),(0,0,0,0))
    if outline:
        om=mask.filter(ImageFilter_max(outline*ss*2+1))
        o=Image.new("RGBA",(W,H),outline_color+(255,)); rgba.paste(o,(0,0),om)
    fill=Image.new("RGBA",(W,H),color+(255,))
    if grad:
        px=fill.load()
        c0,c1=grad
        for y in range(H):
            tt=y/max(1,H-1); c=tuple(int(c0[i]+(c1[i]-c0[i])*tt) for i in range(3))
            for x in range(W): px[x,y]=c+(255,)
    rgba.paste(fill,(0,0),mask)
    out=rgba.resize((max(1,W//ss),max(1,H//ss)),Image.LANCZOS)
    return out
def ImageFilter_max(n):
    from PIL import ImageFilter
    return ImageFilter.MaxFilter(n if n%2 else n+1)
def paste_flipped(im, layer, box, align="center", flip=True, dy=0):
    x0,y0,x1,y1=box
    if flip: layer=ImageOps.flip(layer)
    bw,bh=x1-x0,y1-y0
    if align=="center": px=x0+(bw-layer.width)//2
    elif align=="left": px=x0
    else: px=x1-layer.width
    py=y0+(bh-layer.height)//2+dy
    base=im.convert("RGBA")
    base.alpha_composite(layer,(px,py))
    return base

META=FD+"Metamorphous-Regular.ttf"; ALM=FD+"Almendra-Regular.ttf"  # descargar a la carpeta fonts\ (ver traspaso)
def cap_size(fp, target):
    best=6
    for s in range(6,90):
        f=ImageFont.truetype(fp,s); l,t,r,b=f.getbbox("H")
        if b-t<=target: best=s
        else: break
    return best
def sample_grad(im, mask_img, box):
    """colores de relleno (arriba, abajo) del texto original en orientación almacenada"""
    arr=np.array(im.convert("RGB")).astype(int)
    x0,y0,x1,y1=box
    reg=arr[y0:y1,x0:x1]; m=mask_img>0
    lum=reg.sum(2)/3
    fill=m&(lum>95)
    ys=np.where(m.any(1))[0]
    if len(ys)<3: return (200,200,200),(200,200,200)
    ya,yb=ys.min(),ys.max(); h=yb-ya+1
    def med(a,b):
        sel=fill.copy(); sel[:ya+a,:]=False; sel[ya+b:,:]=False
        px=reg[sel]
        return tuple(int(v) for v in np.median(px,axis=0)) if len(px)>5 else (200,200,200)
    return med(0,h//2), med(h//2,h)
def label_small_caps(word, big_cap, small_cap, grad_up, outline_col, fp=META, ss=4, stroke=0.45, outline=1, first_up=None):
    word=word.upper(); parts=[]
    for i,ch in enumerate(word):
        cap=big_cap if i==0 else small_cap
        s=cap_size(fp,cap)
        g=first_up if (i==0 and first_up) else grad_up
        L=render_text(ch,fp,s,g[0],outline=outline,outline_color=outline_col,grad=g,ss=ss,stroke=stroke)
        f=ImageFont.truetype(fp,s*ss); l,t,r,b=f.getbbox(ch)
        hb=ImageFont.truetype(fp,s*ss).getbbox("H")[3]
        # baseline dentro del layer = (hb - t)/ss + pad ; render_text usa pad=(outline+2)*ss
        pad=(outline+2)
        base=(hb-t)/ss+pad
        parts.append((L,base))
    maxbase=max(b for _,b in parts); maxbelow=max(L.height-b for L,b in parts)
    W=sum(L.width-2 for L,_ in parts)+2; H=int(maxbase+maxbelow)+2
    out=Image.new("RGBA",(W,H),(0,0,0,0)); x=0
    for L,b in parts:
        out.alpha_composite(L,(x,int(round(maxbase-b)))); x+=L.width-2
    return out
def do_label(im, word, region, big_cap=21, small_cap=14, max_w=118, fp=META, thr=45, outline_col=(22,12,8), pal=None, first_pal=None):
    _,mask=erase(im,region,thr=thr,dil=1,med=21)
    im2,_m2=erase(im,region,thr=28,dil=2,med=21)
    n,lab,st,_=cv2.connectedComponentsWithStats((mask>0).astype(np.uint8),connectivity=8)
    keep=[i for i in range(1,n) if st[i,cv2.CC_STAT_AREA]>=12]
    clean=np.isin(lab,keep).astype(np.uint8)*255
    ys,xs=np.where(clean>0)
    x0,x1=xs.min()+region[0],xs.max()+region[0]; y0,y1=ys.min()+region[1],ys.max()+region[1]
    top,bot=pal
    grad_up=(bot,top)   # capa derecha; al voltear queda top arriba
    first_up=(first_pal[1],first_pal[0]) if first_pal else None
    bc,sc=big_cap,small_cap
    L=label_small_caps(word,bc,sc,grad_up,outline_col,fp=fp,first_up=first_up)
    while L.width>max_w and bc>10:
        bc-=1; sc=max(8,int(sc*bc/ (bc+1))); L=label_small_caps(word,bc,sc,grad_up,outline_col,fp=fp,first_up=first_up)
    cx=(x0+x1)//2; cy=(y0+y1)//2
    box=(cx-max_w//2,cy-L.height//2-1,cx+max_w//2,cy+L.height//2+2)
    out=paste_flipped(im2,L,box,align="center")
    return out,(x0,y0,x1,y1),(top,bot)
