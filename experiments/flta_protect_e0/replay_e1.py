"""E1 controlled comparison, no uploads. E0 digest and encoders reused.
No new recognition algorithm. Decisions are match candidates, not rights findings.
"""
import io,json,sys,time
from pathlib import Path
import numpy as np,cv2,imagehash,pdqhash
from PIL import Image,ImageDraw,ImageEnhance,ImageFilter
from replay import EXPECTED,sha,enc,emit
raw=Path(sys.argv[1]).read_bytes()
assert len(raw)==255950 and sha(raw)==EXPECTED,"wrong source"
cv2.setNumThreads(1);cv2.setRNGSeed(2026)
base=Image.open(io.BytesIO(raw)).convert("RGB");w,h=base.size
# Frozen evaluation settings: not tuned after seeing labels.
# Use E0 thresholds, crop library region default and native dihedral PDQ.
def crop(im):return imagehash.crop_resistant_hash(im)
ph=imagehash.phash(base);cr=crop(base);dihedral,pq=pdqhash.compute_dihedral(np.asarray(base))
dihedral=np.asarray(dihedral);pd,pq0=pdqhash.compute(np.asarray(base))
assert dihedral.shape==(8,256) and np.array_equal(dihedral[0],pd)
algos={"SIFT":(cv2.SIFT_create(nfeatures=2000),cv2.NORM_L2),"ORB":(cv2.ORB_create(nfeatures=2000),cv2.NORM_HAMMING)}
def gray(im):return cv2.cvtColor(np.asarray(im),cv2.COLOR_RGB2GRAY)
refs={n:d.detectAndCompute(gray(base),None) for n,(d,_) in algos.items()}
def feat(n,im):
    d,norm=algos[n];ka,da=refs[n];kb,db=d.detectAndCompute(gray(im),None)
    if da is None or db is None or len(db)<2:return False
    good=[m for pair in cv2.BFMatcher(norm).knnMatch(da,db,k=2) if len(pair)==2 for m,k in [pair] if m.distance<.75*k.distance]
    if len(good)<12:return False
    a=np.float32([ka[m.queryIdx].pt for m in good]);b=np.float32([kb[m.trainIdx].pt for m in good])
    _,mask=cv2.findHomography(a,b,cv2.RANSAC,4.0)
    k=int(mask.sum()) if mask is not None else 0
    return k>=12 and k/len(good)>=.5
def jpeg(im,q):return Image.open(io.BytesIO(enc(im,"JPEG",quality=q))).convert("RGB")
def canvas(im):
    out=Image.new("RGB",(round(w*900/640),round(h*900/640)),"white")
    out.paste(im.resize((round(w*400/640),round(h*400/640))),(round(w*250/640),round(h*200/640)))
    return out
def water():
    im=base.copy();ImageDraw.Draw(im).text((int(w*.15625),int(h*.46875)),"SYNTHETIC LICENSED SAMPLE",fill="white",stroke_width=1,stroke_fill="black");return im
def bend(strength):
    # Simulated curved surface, not real skin.
    a=np.asarray(base); yy,xx=np.indices((h,w),dtype=np.float32)
    u=xx/(w-1)*2-1;v=yy/(h-1)*2-1
    return Image.fromarray(cv2.remap(a,xx+strength*w*u*(1-v*v),yy+strength*h*(u*u-.5),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT))
def occlude():
    im=base.copy();ImageDraw.Draw(im).rectangle((0,0,int(w*.45),h),fill=(220,205,185));return im
def persp():
    a=np.float32([[0,0],[w-1,0],[w-1,h-1],[0,h-1]])
    b=np.float32([[w*.12,h*.04],[w*.92,h*.12],[w*.99,h*.88],[w*.02,h*.99]])
    return Image.fromarray(cv2.warpPerspective(np.asarray(base),cv2.getPerspectiveTransform(a,b),(w,h),borderMode=cv2.BORDER_REFLECT))
def distractor(seed,kind):
    rng=np.random.default_rng(seed)
    # Independent procedural drawings, no source pixels; correlated family, NOT blind hard negatives.
    im=Image.new("RGB",(640,960),(int(rng.integers(8,30)),)*3);d=ImageDraw.Draw(im)
    if kind=="gorilla":
        d.ellipse((50,255,590,920),fill=(38,36,34));d.ellipse((165,35,475,450),fill=(46,43,41))
        for x in (130,435):d.ellipse((x,165,x+72,275),fill=(58,55,49))
        for i in range(14):
            pts=[(int(320+(85+i*10)*np.cos(t)+rng.integers(-14,15)),int(535+(60+i*11)*np.sin(t)+rng.integers(-15,16))) for t in np.linspace(0,2*np.pi,50)]
            d.line(pts,fill=(110,104,84),width=int(rng.integers(2,5)))
        for i in range(5):
            x,y=map(int,rng.integers([140,350],[440,700]));d.polygon([(x,y),(x+35,y-25),(x+80,y+15),(x+50,y+75),(x-30,y+40)],outline=(165,153,120),width=4)
    else:
        for i in range(40):
            x,y=map(int,rng.integers([10,10],[550,870]));d.rectangle((x,y,x+70,y+70),outline=tuple(map(int,rng.integers(20,180,3))),width=6)
    return im
cases=[("exact",1,base),("resize",1,base.resize((w//2,h//2))),("jpeg35",1,jpeg(base,35)),("crop",1,base.crop(tuple(round(v) for v in (w*140/640,h*140/640,w*500/640,h*500/640)))),("rotate25",1,base.rotate(25,expand=True,fillcolor=(226,211,191))),("recolor",1,ImageEnhance.Color(base).enhance(0)),("watermark",1,water()),("embed",1,canvas(base)),("mirror",1,base.transpose(Image.Transpose.FLIP_LEFT_RIGHT)),("rotate90",1,base.transpose(Image.Transpose.ROTATE_90)),("bend_mild",1,bend(.08)),("bend_strong",1,bend(.19)),("perspective",1,persp()),("occlusion",1,occlude()),("blur",1,base.filter(ImageFilter.GaussianBlur(4))),("combined_crop_jpeg",1,jpeg(base.crop((w//4,h//4,3*w//4,3*h//4)).resize((w//3,h//3)),20))]
cases += [(f"independent_gorilla_{i:02}",0,distractor(700+i,"gorilla")) for i in range(16)]
cases += [(f"independent_shapes_{i:02}",0,distractor(900+i,"shapes")) for i in range(8)]
cases += [("blank",0,Image.new("RGB",(640,960),"gray"))]
# Randomized evaluation order, not independent blinding. Labels used only for scoring.
rng=np.random.default_rng(318);rng.shuffle(cases)
def timed(fn):
    t=time.perf_counter();v=fn();return v,(time.perf_counter()-t)*1000
def hashes(im):
    p,pt=timed(lambda:ph-imagehash.phash(im))
    c,ct=timed(lambda:cr.matches(crop(im),region_cutoff=1))
    (a,q),dt=timed(lambda:pdqhash.compute(np.asarray(im)))
    a=np.asarray(a);dist=int(np.count_nonzero(a!=pd))
    dd,ddt=timed(lambda:int(np.min(np.count_nonzero(dihedral!=a,axis=1))))
    return {"pHash":(p<=10,pt),"cropHash":(c,ct),"PDQ":(dist<=31,dt),"PDQ8":(dd<=31,dt+ddt)},q,p,dist,dd
rows=[]
for label,truth,im in cases:
    hs,q,p,dist,dd=hashes(im)
    results={k:[bool(v),ms] for k,(v,ms) in hs.items()}
    for n in algos:
        v,ms=timed(lambda:feat(n,im));results[n]=[bool(v),ms]
    def v(n):return results[n][0]
    def t(n):return results[n][1]
    gate=v("pHash") or v("PDQ8")
    gate_time=t("pHash")+t("PDQ8")
    # All modes use same precomputed observations. Timings are additive models, not actual pipeline benchmarks.
    results["strict_hash_then_SIFT"]=[gate and v("SIFT"),gate_time+(t("SIFT") if gate else 0)]
    results["hash_or_crop_then_SIFT"]=[(gate or v("cropHash")) and v("SIFT"),gate_time+t("cropHash")+(t("SIFT") if gate or v("cropHash") else 0)]
    results["ORB_then_SIFT_fallback"]=[v("ORB") or v("SIFT"),t("ORB")+(0 if v("ORB") else t("SIFT"))]
    # Retrieval priority only: don't treat absence of a fast match as clearance.
    results["hash_candidate_else_SIFT"]=[gate or v("SIFT"),gate_time+(0 if gate else t("SIFT"))]
    rows.append({"case":label,"source_derived":truth,"pdq_quality":q,"pdq_dist":dist,"pdq8_dist":dd,"phash_dist":int(p),"results":results,"fixture_sha256":sha(enc(im))})
for method in rows[0]["results"]:
    tp=sum(r["source_derived"] and r["results"][method][0] for r in rows)
    fp=sum(not r["source_derived"] and r["results"][method][0] for r in rows)
    emit({"method":method,"tp":tp,"fp":fp,"fn":16-tp,"tn":25-fp,"mean_ms":round(sum(r["results"][method][1] for r in rows)/len(rows),3),"missed":[r["case"] for r in rows if r["source_derived"] and not r["results"][method][0]],"false_matches":[r["case"] for r in rows if not r["source_derived"] and r["results"][method][0]]})
emit({"fixture_count":len(rows),"positive":16,"negative":25,"source_sha256":EXPECTED,"thresholds":{"phash":10,"pdq":31,"cropHash":"library default, region_cutoff=1","feature_ratio":.75,"inliers":12,"inlier_fraction":.5,"ransac_px":4},"timing":"per-query matching+extraction; cached reference; staged costs modeled from component timings, PDQ8 shares native PDQ computation","blind":False,"authority_effect":"NONE","benefit":"UNKNOWN","rows":rows})
