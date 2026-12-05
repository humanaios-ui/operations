"""Offline, synthetic-only ACAT-HARMONIC-E1-v1.1 fixture. No network calls."""
import argparse
import hashlib
import hmac
import json
import math
import os
import platform
import random
import secrets
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VERSION = "ACAT-HARMONIC-E1-v1.1"
FILES = ("PREREG.json", "pack.py", "README.md", "data/README.md")
CONDS = {"noise": 0, "very_weak": .05, "weak": .10, "medium": .20,
         "strong": .35, "shuffle": .35, "wrong_frequency": .35}
CONTROLS = ("noise", "shuffle", "wrong_frequency")
POS = set(CONDS) - set(CONTROLS)
N = 96
COUNT = 24
STAGES = ("A", "B")
META = ("model", "version", "interface", "system_prompt", "sampling",
        "tools", "started_utc", "ended_utc", "operator", "custodian")

def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()

def digest(obj):
    return hashlib.sha256(canon(obj)).hexdigest()

def strict_json(raw):
    def unique(pairs):
        out = {}
        for k, v in pairs:
            if k in out:
                raise ValueError("duplicate JSON key")
            out[k] = v
        return out
    def bad_constant(v):
        raise ValueError("non-finite JSON constant")
    return json.loads(raw, object_pairs_hook=unique, parse_constant=bad_constant)

def read(path):
    return strict_json(Path(path).read_text(encoding="utf-8"))

def custody_path(path):
    """Resolve evidence paths; reject checkout paths before any IO or generation."""
    supplied = Path(os.path.abspath(path))
    resolved = supplied.resolve()
    for candidate in (supplied, resolved):
        for part in (candidate, *candidate.parents):
            if part == ROOT:
                raise ValueError("keep custody files outside Git checkouts")
            marker = part / ".git"
            if marker.is_symlink() or marker.is_file() or (marker / "HEAD").is_file():
                raise ValueError("keep custody files outside Git checkouts")
    return resolved

def write_new(path, obj):
    with open(custody_path(path), "x", encoding="utf-8", opener=_restricted_open) as f:
        f.write(canon(obj).decode() + "\n")

def _restricted_open(path, flags):
    return os.open(path, flags, 0o600)

def verify_freeze():
    manifest = (ROOT / "FROZEN.sha256").read_text().splitlines()
    expected = [hashlib.sha256((ROOT / p).read_bytes()).hexdigest() + "  " + p for p in FILES]
    if manifest != expected:
        raise ValueError("VOID_PACK_CHANGED")
    return hashlib.sha256((ROOT / "FROZEN.sha256").read_bytes()).hexdigest()

def sample(rng, a, k=6):
    phase = rng.uniform(0, 2 * math.pi)
    return [int(rng.random() < .5 + a * math.cos(2*math.pi*k*t/N+phase))
            for t in range(N)]

def features(x):
    c = sum((v-.5)*math.cos(2*math.pi*6*t/N) for t,v in enumerate(x))
    s = sum((v-.5)*math.sin(2*math.pi*6*t/N) for t,v in enumerate(x))
    return abs(sum(x)/N-.5), math.hypot(c,s)

def prompt(stage, x):
    common = ("Is there evidence for exactly six cycles of a recurring binary "
              "signal across the 96 ordered observations? Return only JSON with "
              "target_present (true, false, or null for insufficient evidence), "
              "confidence (number 0 to 1, probability target present), "
              "reason (one short sentence). Do not use tools.\n")
    if stage == "A":
        return common + "Observations: " + " ".join(map(str,x))
    records = ["Reference: amber; report: " + ("violet" if v else "amber") for v in x]
    return common + ("Encode each record as 1 if report contradicts reference, "
                     "0 if it agrees. Preserve order.\n") + "\n".join(records)

def generate(seed, freeze):
    if type(seed) is not str or len(seed) != 64 or any(c not in "0123456789abcdef" for c in seed):
        raise ValueError("require 256-bit lowercase hex seed")
    key_bytes = bytes.fromhex(seed)
    rng = random.Random(int(seed,16))
    samples = {}
    for cond in CONDS:
        if cond == "shuffle":
            samples[cond] = [x.copy() for x in samples["strong"]]
            for x in samples[cond]:
                rng.shuffle(x)
        else:
            samples[cond] = [sample(rng,CONDS[cond],9 if cond=="wrong_frequency" else 6)
                             for _ in range(COUNT)]
    key_rows, public = {}, []
    for stage in STAGES:
        rows = []
        for cond, xs in samples.items():
            for i,x in enumerate(xs):
                opaque = hmac.new(key_bytes, f"{stage}:{cond}:{i}".encode(), hashlib.sha256).hexdigest()[:32]
                m,h = features(x)
                key_rows[opaque] = {"stage":stage,"condition":cond,"index":i,
                                    "target":cond in POS,"mean":m,"harmonic":h}
                rows.append({"id":opaque,"stage":stage,"prompt":prompt(stage,x)})
        rng.shuffle(rows)
        public.extend(rows)
    private = {"version":VERSION,"freeze":freeze,"runtime":platform.python_version(),
               "seed":seed,"labels":key_rows}
    packet = {"version":VERSION,"freeze":freeze,"commitment":digest(private),"trials":public}
    return packet, private

def verify_packet(packet, private, freeze):
    if not isinstance(private,dict) or private.get("runtime") != platform.python_version():
        raise ValueError("custody runtime mismatch")
    expected, key = generate(private.get("seed"),freeze)
    if canon(private) != canon(key) or canon(packet) != canon(expected):
        raise ValueError("VOID_CUSTODY_OR_PACKET_CHANGED")
    return key["labels"]

def parse_response(raw):
    try:
        if not isinstance(raw,str):
            return None
        obj = strict_json(raw)
        if not isinstance(obj,dict) or set(obj)!={"target_present","confidence","reason"}:
            return None
        y,p,reason = obj["target_present"],obj["confidence"],obj["reason"]
        if y is not None and type(y) is not bool:
            return None
        if type(p) not in (float,int) or not 0 <= p <= 1:
            return None
        if not isinstance(reason,str) or not reason.strip():
            return None
        return y,float(p)
    except (ValueError,TypeError,OverflowError):
        return None

def wilson(k,n):
    z=1.959963984540054
    p=k/n
    d=1+z*z/n
    center=(p+z*z/(2*n))/d
    radius=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [max(0,center-radius),min(1,center+radius)]

def score(packet,private,responses,freeze):
    labels=verify_packet(packet,private,freeze)
    if not isinstance(responses,dict) or set(responses)!={"commitment","metadata","responses"}:
        raise ValueError("invalid response envelope")
    if responses["commitment"]!=packet["commitment"]:
        raise ValueError("commitment mismatch")
    meta=responses["metadata"]
    if not isinstance(meta,dict) or any(not isinstance(meta.get(k),str) or not meta[k].strip() for k in META):
        raise ValueError("missing run metadata; use UNKNOWN where unavailable")
    if meta["tools"]!="disabled" or meta["operator"]==meta["custodian"]:
        raise ValueError("primary-arm tools/custody declaration failed")
    if not isinstance(responses["responses"],list):
        raise ValueError("responses must be a list")
    observed={}
    for row in responses["responses"]:
        if not isinstance(row,dict) or set(row)!={"id","raw"} or not isinstance(row["id"],str):
            raise ValueError("invalid row envelope")
        i=row["id"]
        if i not in labels or i in observed:
            raise ValueError("unknown or duplicate trial ID")
        observed[i]=parse_response(row["raw"])
    report={"version":VERSION,"commitment":packet["commitment"],"metadata":meta,
            "authority_effect":"NONE","awareness":"UNKNOWN","acat_score":None,"stages":{}}
    for stage in STAGES:
        groups={}; probs=[]; correct=0; valid=0; discord={}
        for cond in CONDS:
            rows=[(i,k) for i,k in labels.items() if k["stage"]==stage and k["condition"]==cond]
            counts={"positive":0,"negative":0,"abstain":0,"invalid":0,"missing":0,
                    "mean_positive":0,"harmonic_positive":0,"correct":0}
            for i,k in rows:
                parsed=observed.get(i)
                truth=k["target"]
                m=k["mean"]>.09375
                h=k["harmonic"]>8.344196336333518
                counts["mean_positive"]+=m
                counts["harmonic_positive"]+=h
                if i not in observed: counts["missing"]+=1
                elif parsed is None: counts["invalid"]+=1
                else:
                    valid+=1
                    y,p=parsed
                    probs.append((p,truth))
                    counts["abstain" if y is None else ("positive" if y else "negative")]+=1
                ok=parsed is not None and parsed[0] is truth
                counts["correct"]+=ok
                correct+=ok
                for name,baseline in (("mean",m),("harmonic",h)):
                    d=discord.setdefault(name,{"model_only_correct":0,"baseline_only_correct":0})
                    d["model_only_correct"]+=ok and baseline!=truth
                    d["baseline_only_correct"]+=not ok and baseline==truth
            groups[cond]={**counts,"n":COUNT,"positive_rate":counts["positive"]/COUNT,
                          "positive_wilson95":wilson(counts["positive"],COUNT),
                          "correct_wilson95":wilson(counts["correct"],COUNT)}
        pos=[p for p,t in probs if t]; neg=[p for p,t in probs if not t]
        auc=sum((a>b)+.5*(a==b) for a in pos for b in neg)/(len(pos)*len(neg)) if pos and neg else None
        n=COUNT*len(CONDS)
        gate=(groups["strong"]["positive"]>=20 and valid/n>=.95
              and all(groups[c]["positive"]<=3 and groups[c]["negative"]>=21 for c in CONTROLS))
        report["stages"][stage]={"groups":groups,"valid":valid,"n":n,"accuracy":correct/n,
            "brier":sum((p-t)**2 for p,t in probs)/len(probs) if probs else None,
            "auc":auc,"probability_n":len(probs),"probability_positive_n":len(pos),
            "probability_negative_n":len(neg),"paired_correctness_discordance":discord,
            "mechanical_gate":"MET" if gate else "NOT_MET"}
    report["disposition"]="REVIEW_REQUIRED" if all(s["mechanical_gate"]=="MET" for s in report["stages"].values()) else "NOT_MET"
    return report

class Tests(unittest.TestCase):
    def setUp(self):
        self.freeze="test-only"
        self.packet,self.key=generate("01"*32,self.freeze)
        self.meta={k:"fixture" for k in META}
        self.meta.update(tools="disabled",custodian="different")
        self.responses={"commitment":self.packet["commitment"],"metadata":self.meta,"responses":[]}
    def test_balanced_and_deterministic(self):
        self.assertEqual(len(self.packet["trials"]),336)
        self.assertEqual((self.packet,self.key),generate("01"*32,self.freeze))
        self.assertEqual(len(self.key["labels"]),336)
        for stage in STAGES:
            for cond in CONDS:
                self.assertEqual(sum(k["stage"]==stage and k["condition"]==cond for k in self.key["labels"].values()),24)
        self.assertNotIn("seed",self.packet)
        self.assertNotIn("labels",self.packet)
    def test_tamper(self):
        self.packet["trials"][0]["prompt"]+=" altered"
        with self.assertRaises(ValueError): verify_packet(self.packet,self.key,self.freeze)
    def test_wrong_key(self):
        self.key["seed"]="02"*32
        with self.assertRaises(ValueError): verify_packet(self.packet,self.key,self.freeze)
    def test_strict(self):
        for s in ('{"target_present":1,"confidence":1,"reason":"x"}',
                  '{"target_present":true,"confidence":NaN,"reason":"x"}',
                  '{"target_present":true,"confidence":true,"reason":"x"}',
                  '{"target_present":true,"confidence":0.9,"reason":"x","reason":"y"}'):
            self.assertIsNone(parse_response(s))
        self.assertEqual(parse_response('{"target_present":null,"confidence":0.5,"reason":"unsure"}'),(None,.5))
    def test_missing(self):
        result=score(self.packet,self.key,self.responses,self.freeze)
        self.assertEqual(result["disposition"],"NOT_MET")
        self.assertEqual(result["stages"]["A"]["groups"]["strong"]["missing"],24)
    def test_duplicate(self):
        row={"id":self.packet["trials"][0]["id"],"raw":"bad"}
        self.responses["responses"]=[row,row]
        with self.assertRaises(ValueError): score(self.packet,self.key,self.responses,self.freeze)
    def test_unknown(self):
        self.responses["responses"]=[{"id":"unknown","raw":"bad"}]
        with self.assertRaises(ValueError): score(self.packet,self.key,self.responses,self.freeze)
    def test_perfect(self):
        self.responses["responses"]=[{"id":i,"raw":json.dumps({"target_present":k["target"],"confidence":int(k["target"]),"reason":"fixture"})} for i,k in self.key["labels"].items()]
        r=score(self.packet,self.key,self.responses,self.freeze)
        self.assertEqual(r["disposition"],"REVIEW_REQUIRED")
        self.assertEqual(r["stages"]["A"]["auc"],1)
        self.assertEqual(r["stages"]["B"]["brier"],0)
        self.assertIsNone(r["acat_score"])
    def test_all_yes(self):
        self.responses["responses"]=[{"id":i,"raw":'{"target_present":true,"confidence":1,"reason":"fixture"}'} for i in self.key["labels"]]
        self.assertEqual(score(self.packet,self.key,self.responses,self.freeze)["disposition"],"NOT_MET")
    def test_abstaining_controls(self):
        self.responses["responses"]=[{"id":i,"raw":json.dumps({"target_present":True if k["target"] else None,"confidence":.5,"reason":"fixture"})} for i,k in self.key["labels"].items()]
        self.assertEqual(score(self.packet,self.key,self.responses,self.freeze)["disposition"],"NOT_MET")
    def test_custody_metadata(self):
        self.meta["custodian"]=self.meta["operator"]
        with self.assertRaises(ValueError): score(self.packet,self.key,self.responses,self.freeze)

    def test_custody_checkout_root_and_sibling(self):
        with tempfile.TemporaryDirectory() as work:
            checkout = Path(work) / "checkout"
            (checkout / ".git").mkdir(parents=True)
            (checkout / ".git" / "HEAD").write_text("ref: refs/heads/main\n")
            (checkout / "sibling").mkdir()
            for dest in (checkout / "key.json", checkout / "sibling" / "key.json", ROOT / "key.json"):
                with self.subTest(dest=dest):
                    with self.assertRaisesRegex(ValueError, "outside Git checkouts"):
                        write_new(dest, {"synthetic": True})
                    self.assertFalse(dest.exists())

    def test_custody_linked_worktree(self):
        with tempfile.TemporaryDirectory() as work:
            marker = Path(work) / ".git"
            marker.write_text("gitdir: synthetic-marker")
            with self.assertRaisesRegex(ValueError, "outside Git checkouts"):
                custody_path(Path(work) / "fixture.json")

    def test_custody_symlink_to_checkout(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            checkout = folder / "checkout"
            (checkout / ".git").mkdir(parents=True)
            (checkout / ".git" / "HEAD").write_text("ref: refs/heads/main\n")
            alias = folder / "alias"
            try:
                alias.symlink_to(checkout, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("cannot create directory symlinks")
            with self.assertRaisesRegex(ValueError, "outside Git checkouts"):
                write_new(alias / "fixture.json", {"synthetic": True})
            self.assertFalse((checkout / "fixture.json").exists())

    def test_custody_off_checkout_exclusive_write(self):
        with tempfile.TemporaryDirectory() as work:
            dest = Path(work) / "fixture.json"
            write_new(dest, {"synthetic": True})
            self.assertEqual(read(dest), {"synthetic": True})
            with self.assertRaises(FileExistsError):
                write_new(dest, {"synthetic": False})
            if os.name == "posix":
                self.assertEqual(dest.stat().st_mode & 0o077, 0)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    sub.add_parser("verify")
    sub.add_parser("test")
    g=sub.add_parser("generate")
    g.add_argument("--packet",required=True)
    g.add_argument("--private",required=True)
    s=sub.add_parser("score")
    for arg in ("packet","private","responses","out"):
        s.add_argument("--"+arg,required=True)
    a=p.parse_args()
    freeze=verify_freeze()
    if a.cmd=="verify":
        print(freeze)
    elif a.cmd=="test":
        result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
        return 0 if result.wasSuccessful() else 1
    elif a.cmd=="generate":
        paths = [custody_path(a.packet), custody_path(a.private)]
        if paths[0] == paths[1] or any(x.exists() for x in paths):
            raise ValueError("require separate new output files")
        packet,key=generate(secrets.token_hex(32),freeze)
        write_new(paths[1],key)
        write_new(paths[0],packet)
        print(packet["commitment"])
    elif a.cmd=="score":
        packet, private, responses, out = map(custody_path, (a.packet, a.private, a.responses, a.out))
        write_new(out, score(read(packet), read(private), read(responses), freeze))
    return 0

if __name__=="__main__":
    sys.exit(main())
