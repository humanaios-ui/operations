"""FLTA-PROTECT-E0. Exact public DRIP asset; temporary research copies only.
No network during replay, no image outputs in logs, no legal infringement inference.
Modes are independent; errors are failures, not silent skips.
"""
import argparse, hashlib, io, json, os, platform, sys, tempfile, time
from pathlib import Path
from importlib.metadata import version
EXPECTED="31135c9f243ef1a40be33edc0877dc2d34755d2d5248427603423e8c3db60a6e"
SOURCE_COMMIT="001f4d71de418e8a46114f5526b07cfd3b5dba77"
FORK="a8ce9ee2125ae5a4b041a4e37cc1cf10eed0da6b"
def sha(b): return hashlib.sha256(b).hexdigest()
def emit(x): print(json.dumps(x,sort_keys=True),flush=True)
def enc(im,fmt="PNG",**kw):
    b=io.BytesIO();im.save(b,format=fmt,**kw);return b.getvalue()

def detection(raw):
    import cv2, numpy as np, imagehash, pdqhash
    from PIL import Image, ImageDraw, ImageEnhance
    cv2.setNumThreads(1);cv2.setRNGSeed(2026)
    base=Image.open(io.BytesIO(raw)).convert("RGB");w,h=base.size
    # Preserve E0.1 transformation classes, proportions and hard-negative drawings.
    def draw(seed,kind="primate"):
        rng=np.random.default_rng(seed); im=Image.new("RGB",(640,640),(226,211,191));d=ImageDraw.Draw(im)
        if kind=="primate":
            d.ellipse((70,245,570,625),fill=(31,32,37),outline=(120,86,66),width=8)
            d.ellipse((185,65,455,345),fill=(38,40,45),outline=(95,75,65),width=9)
            for x in (160,400):d.ellipse((x,160,x+80,255),fill=(45,44,48),outline=(150,105,80),width=5)
            d.ellipse((245,275,395,465),fill=(110,75,59),outline=(195,156,105),width=5)
            for _ in range(95):
                x,y=map(int,rng.integers([85,300],[555,570]));length=int(rng.integers(8,37))
                d.line((x,y,x+length,y+int(rng.integers(-12,13))),fill=tuple(map(int,rng.integers(65,160,3))),width=2)
            for j in range(8):
                pts=[(int(320+(100+j*9)*np.cos(a)+rng.integers(-5,6)),int(420+(50+j*7)*np.sin(a)+rng.integers(-5,6))) for a in np.linspace(0,2*np.pi,40)]
                d.line(pts,fill=(201,173,118),width=2)
            d.polygon([(290,405),(338,370),(375,420),(345,470),(282,455)],outline=(245,210,154),width=4)
        else:
            for _ in range(24):
                x,y=map(int,rng.integers(20,520,2));d.rectangle((x,y,x+80,y+80),outline=tuple(map(int,rng.integers(0,180,3))),width=7)
        return im
    independent=Image.new("RGB",(640,640),(226,211,191));d=ImageDraw.Draw(independent)
    d.ellipse((110,265,530,615),fill=(31,32,37));d.ellipse((205,70,435,350),fill=(38,40,45));d.ellipse((125,175,220,265),fill=(41,41,45));d.ellipse((420,175,515,265),fill=(41,41,45));d.polygon([(230,350),(410,330),(465,475),(320,560),(180,480)],outline=(201,173,118),width=7);d.line((160,390,480,530),fill=(201,173,118),width=8)
    water=base.copy();ImageDraw.Draw(water).text((int(w*.15625),int(h*.46875)),"SYNTHETIC LICENSED SAMPLE",fill="white",stroke_width=1,stroke_fill="black")
    canvas=Image.new("RGB",(round(w*900/640),round(h*900/640)),"white");canvas.paste(base.resize((round(w*400/640),round(h*400/640))),(round(w*250/640),round(h*200/640)))
    cases=[("exact",1,raw),("resize",1,enc(base.resize((w//2,h//2)))),("jpeg_q35",1,enc(base,"JPEG",quality=35)),("crop_55pct",1,enc(base.crop(tuple(round(v) for v in (w*140/640,h*140/640,w*500/640,h*500/640))))),("rotate_25",1,enc(base.rotate(25,expand=True,fillcolor=(226,211,191)))),("recolor",1,enc(ImageEnhance.Color(base).enhance(0))),("watermark",1,enc(water)),("embedded",1,enc(canvas)),("mirror",1,enc(base.transpose(Image.Transpose.FLIP_LEFT_RIGHT))),("independent_primate",0,enc(independent)),("prior_proxy_template_new_marks",0,enc(draw(42))),("unrelated_shapes",0,enc(draw(13,"other"))),("blank",0,enc(Image.new("RGB",(640,640),"gray")))]
    def gray(b):return cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_GRAYSCALE)
    algos={"SIFT":(cv2.SIFT_create(nfeatures=2000),cv2.NORM_L2),"ORB":(cv2.ORB_create(nfeatures=2000),cv2.NORM_HAMMING)}
    refs={name:det.detectAndCompute(gray(raw),None) for name,(det,_) in algos.items()}
    ph=imagehash.phash(base);pd,pq=pdqhash.compute(np.asarray(base));pd=np.asarray(pd)
    def compare(name,b):
        if name=="SHA256":return int(sha(b)==EXPECTED),{}
        if name=="ImageHash-pHash":
            score=int(ph-imagehash.phash(Image.open(io.BytesIO(b)).convert("RGB")));return int(score<=10),{"distance":score}
        if name=="PDQ":
            hsh,q=pdqhash.compute(np.asarray(Image.open(io.BytesIO(b)).convert("RGB")));score=int(np.count_nonzero(pd!=np.asarray(hsh)));return int(score<=31),{"distance":score,"quality":int(q),"reference_quality":int(pq)}
        det,norm=algos[name];ka,da=refs[name];kb,db=det.detectAndCompute(gray(b),None)
        if da is None or db is None or len(db)<2:return 0,{"inliers":0,"ratio_pass":0}
        good=[m for pair in cv2.BFMatcher(norm).knnMatch(da,db,k=2) if len(pair)==2 for m,n in [pair] if m.distance<.75*n.distance]
        if len(good)<12:return 0,{"inliers":0,"ratio_pass":len(good)}
        a=np.float32([ka[m.queryIdx].pt for m in good]);c=np.float32([kb[m.trainIdx].pt for m in good]);_,mask=cv2.findHomography(a,c,cv2.RANSAC,4.0)
        n=int(mask.sum()) if mask is not None else 0
        return int(n>=12 and n/len(good)>=.5),{"inliers":n,"ratio_pass":len(good)}
    for name in ["SHA256","ImageHash-pHash","PDQ","SIFT","ORB"]:
        rows=[]
        for label,truth,b in cases:
            start=time.perf_counter();match,score=compare(name,b);ms=(time.perf_counter()-start)*1000
            rows.append({"case":label,"truth_source_derivative":truth,"match":match,"query_ms":round(ms,4),"sha256":sha(b),**score})
        tp=sum(r["truth_source_derivative"] and r["match"] for r in rows);fp=sum(not r["truth_source_derivative"] and r["match"] for r in rows)
        emit({"method":name,"tp":tp,"fp":fp,"fn":9-tp,"tn":4-fp,"accuracy":(tp+4-fp)/13,"mean_ms":sum(r["query_ms"] for r in rows)/13,"rows":rows})
    emit({"thresholds":{"phash_hamming":10,"pdq_hamming":31,"feature_ratio":.75,"inliers":12,"inlier_fraction":.5,"ransac_px":4},"versions":{n:version(n) for n in ["ImageHash","pdqhash","opencv-python-headless","numpy","Pillow"]},"notes":"Thresholds exploratory; four negatives from prior proxy are not validated hard negatives for real DRIP. Crop label refers to prior class; linear crop 56.25%, area 31.64%. No internet coverage. Local timings exclude reference extraction."})

def provenance(raw):
    import c2pa
    from PIL import Image
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes,serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID,ObjectIdentifier
    from datetime import datetime,timezone,timedelta
    now=datetime.now(timezone.utc)
    rootkey=ec.generate_private_key(ec.SECP256R1());leafkey=ec.generate_private_key(ec.SECP256R1())
    rootname=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,"FLTA E0 TEST root")]);leafname=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,"FLTA E0 TEST signer")])
    def cert(subject,issuer,key,issuerkey,ca):
        builder=x509.CertificateBuilder().subject_name(subject).issuer_name(issuer).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-timedelta(days=1)).not_valid_after(now+timedelta(days=2)).add_extension(x509.BasicConstraints(ca=ca,path_length=0 if ca else None),critical=True).add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()),critical=False).add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(issuerkey.public_key()),critical=False).add_extension(x509.KeyUsage(digital_signature=not ca,content_commitment=False,key_encipherment=False,data_encipherment=False,key_agreement=False,key_cert_sign=ca,crl_sign=ca,encipher_only=False,decipher_only=False),critical=True)
        if not ca:builder=builder.add_extension(x509.ExtendedKeyUsage([ObjectIdentifier("1.3.6.1.4.1.62558.2.1"),ObjectIdentifier("1.3.6.1.5.5.7.3.4")]),critical=False)
        return builder.sign(issuerkey,hashes.SHA256())
    root=cert(rootname,rootname,rootkey,rootkey,True).public_bytes(serialization.Encoding.PEM)
    leaf=cert(leafname,rootname,leafkey,rootkey,False).public_bytes(serialization.Encoding.PEM)
    key=leafkey.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption())
    settings={"verify":{"remote_manifest_fetch":False},"trust":{"user_anchors":root.decode()},"signer":{"local":{"alg":"es256","sign_cert":(leaf+root).decode(),"private_key":key.decode()}}}
    manifest={"title":"FLTA E0 TEST research derivative, no authorship claim","format":"image/jpeg","claim_generator_info":[{"name":"FLTA-PROTECT-E0","version":"0.2"}],"assertions":[{"label":"c2pa.actions","data":{"actions":[{"action":"c2pa.created","digitalSourceType":"http://cv.iptc.org/newscodes/digitalsourcetype/digitalCreation"}]}},{"label":"org.humanaios.research","data":{"source_sha256":EXPECTED,"scope":"temporary test only; ownership unverified"}}]}
    image=Image.open(io.BytesIO(raw)).convert("RGB")
    src=io.BytesIO(enc(image,"JPEG",quality=92));dst=io.BytesIO()
    settings.pop("signer")
    with c2pa.Context.from_dict(settings) as ctx:
        with c2pa.Signer.from_callback(lambda data:leafkey.sign(data,ec.ECDSA(hashes.SHA256())),c2pa.C2paSigningAlg.ES256,(leaf+root).decode(),tsa_url=None) as signer:
            with c2pa.Builder(manifest,context=ctx) as builder:builder.sign(signer,"image/jpeg",src,dst)
    signed=dst.getvalue()
    def read(data,trust=True):
        cfg={"verify":{"remote_manifest_fetch":False}}
        if trust:cfg["trust"]={"user_anchors":root.decode()}
        with c2pa.Context.from_dict(cfg) as ctx:
            with c2pa.Reader("image/jpeg",io.BytesIO(data),context=ctx) as reader:return json.loads(reader.json())
    def codes(obj):
        if isinstance(obj,dict):return ([obj["code"]] if isinstance(obj.get("code"),str) else [])+[x for v in obj.values() for x in codes(v)]
        if isinstance(obj,list):return [x for v in obj for x in codes(v)]
        return []
    good=read(signed);gc=codes(good)
    emit({"c2pa":"signed","validation_state":good.get("validation_state"),"codes":gc,"source_binding_present":EXPECTED in json.dumps(good),"signed_sha256":sha(signed),"sdk":version("c2pa-python")})
    assert EXPECTED in json.dumps(good) and "claimSignature.validated" in gc and "assertion.dataHash.match" in gc
    assert "signingCredential.trusted" in gc and str(good.get("validation_state","")).lower() in ("trusted","valid")
    # Mutate a JPEG quantization-table value without removing the manifest.
    tamper=bytearray(signed);p=2;changed=False
    while p+4<len(tamper):
        if tamper[p]!=255:break
        marker=tamper[p+1];length=int.from_bytes(tamper[p+2:p+4],"big")
        if marker==0xdb and length>4:
            i=p+5;tamper[i]=tamper[i]%254+1;changed=True;break
        if marker in (0xda,0xd9) or length<2:break
        p+=2+length
    assert changed
    bad=read(bytes(tamper));bc=codes(bad);emit({"c2pa":"tamper","codes":bc,"validation_state":bad.get("validation_state")})
    assert "assertion.dataHash.mismatch" in bc
    untrusted=read(signed,False);uc=codes(untrusted);emit({"c2pa":"untrusted_signer","codes":uc,"validation_state":untrusted.get("validation_state")})
    assert "signingCredential.trusted" not in uc
    stripped=enc(Image.open(io.BytesIO(signed)).convert("RGB"),"JPEG",quality=92)
    try:store=read(stripped)
    except c2pa.C2paError as e:
        emit({"c2pa":"stripped","result":"reader rejected","error_type":type(e).__name__})
    else:
        assert not store.get("active_manifest");emit({"c2pa":"stripped","result":"no active manifest"})
    emit({"c2pa":"PASS","scope":"test trust anchor only; no timestamp, identity or ownership proof"})

def evidence(raw):
    from securesystemslib.signer import CryptoSigner
    from in_toto.models.layout import Layout,Step
    from in_toto.models.metadata import Metablock,Metadata
    from in_toto.runlib import in_toto_run,in_toto_match_products
    from in_toto.verifylib import in_toto_verify
    from in_toto.exceptions import RuleVerificationError,LinkNotFoundError,ThresholdVerificationError
    owner,collector,reviewer,outsider=[CryptoSigner.generate_ed25519() for _ in range(4)]
    def kd(s):return {**s.public_key.to_dict(),"keyid":s.public_key.keyid}
    layout=Layout();layout.set_relative_expiration(days=1)
    for s in (collector,reviewer):layout.add_functionary_key(kd(s))
    collect=Step(name="collect",pubkeys=[collector.public_key.keyid])
    review=Step(name="review",pubkeys=[reviewer.public_key.keyid])
    for step,materials,products in [(collect,["REQUIRE drip.webp","ALLOW drip.webp","DISALLOW *"],["REQUIRE receipt.json","CREATE receipt.json","DISALLOW *"]),(review,["REQUIRE receipt.json","MATCH receipt.json WITH PRODUCTS FROM collect","DISALLOW *"],["REQUIRE reviewed.json","CREATE reviewed.json","DISALLOW *"])]:
        for rule in materials:step.add_material_rule_from_string(rule)
        for rule in products:step.add_product_rule_from_string(rule)
    layout.steps=[collect,review]
    root=Metablock(signed=layout);root.create_signature(owner)
    prior=Path.cwd()
    with tempfile.TemporaryDirectory() as tmp:
        try:
            os.chdir(tmp);Path("drip.webp").write_bytes(raw)
            ccmd=[sys.executable,"-c","import hashlib,json,pathlib; p=pathlib.Path('drip.webp');pathlib.Path('receipt.json').write_text(json.dumps({'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'scope':'test-only','authority':'NONE'}))"]
            rcmd=[sys.executable,"-c","import hashlib,json,pathlib; p=pathlib.Path('receipt.json');pathlib.Path('reviewed.json').write_text(json.dumps({'receipt_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'review':'synthetic-key-only'}))"]
            # Expected commands are only warnings in upstream; bind and independently compare explicitly.
            collect.expected_command=ccmd;review.expected_command=rcmd
            root=Metablock(signed=layout);root.create_signature(owner)
            in_toto_run("collect",["drip.webp"],["receipt.json"],ccmd,signer=collector)
            in_toto_run("review",["receipt.json"],["reviewed.json"],rcmd,signer=reviewer)
            keys={owner.public_key.keyid:kd(owner)}
            verify=lambda:in_toto_verify(root,keys,link_dir_path=".")
            verify();review_path=Path("review."+reviewer.public_key.keyid[:8]+".link");original=review_path.read_bytes()
            link=Metadata.load(str(review_path));assert link.get_payload().command==rcmd
            cpath=Path("collect."+collector.public_key.keyid[:8]+".link");assert Metadata.load(str(cpath)).get_payload().command==ccmd
            assert not any(in_toto_match_products(link.get_payload(),paths=["reviewed.json"]))
            emit({"in_toto":"valid_chain_and_current_product","result":"PASS"})
            original_receipt=Path("receipt.json").read_bytes()
            Path("receipt.json").write_bytes(b"changed before review")
            in_toto_run("review",["receipt.json"],["reviewed.json"],rcmd,signer=reviewer)
            try:verify()
            except RuleVerificationError:emit({"in_toto":"changed_intermediate","result":"REJECT"})
            else:raise AssertionError("changed intermediate accepted")
            review_path.write_bytes(original);Path("receipt.json").write_bytes(original_receipt)
            # Same metadata, wrong signer; must be rejected even if named like authorized link.
            forged=Metablock(signed=link.get_payload());forged.create_signature(outsider);forged.dump(str(review_path))
            try:verify()
            except (LinkNotFoundError,ThresholdVerificationError):emit({"in_toto":"wrong_signer","result":"REJECT"})
            else:raise AssertionError("wrong signer accepted")
            review_path.write_bytes(original);verify()
            assert any(in_toto_match_products(link.get_payload(),paths=["reviewed.json"]))
            emit({"in_toto":"changed_current_product","result":"REJECT by product match; metadata alone still verifies"})
            emit({"in_toto":"PASS","fork_commit":FORK,"scope":"synthetic keys in same runtime; not independent human verification"})
        finally:os.chdir(prior)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["detection","provenance","evidence"]);p.add_argument("asset",type=Path);a=p.parse_args()
    raw=a.asset.read_bytes()
    if len(raw)!=255950 or sha(raw)!=EXPECTED or raw[:4]!=b"RIFF" or raw[8:12]!=b"WEBP":raise SystemExit("HOLD: wrong DRIP asset")
    emit({"mode":a.mode,"source_commit":SOURCE_COMMIT,"source_sha256":EXPECTED,"bytes":len(raw),"python":platform.python_version(),"authority_effect":"NONE","benefit":"UNKNOWN","permission":"operator bounded temporary research; no legal ownership proof"})
    {"detection":detection,"provenance":provenance,"evidence":evidence}[a.mode](raw)
