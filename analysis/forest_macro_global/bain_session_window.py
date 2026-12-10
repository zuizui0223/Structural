#!/usr/bin/env python3
"""One documented session-representation diagnosis; count outcomes unchanged."""
import collections as co,csv,io,json,pathlib,re,datetime as dt
from bain_source_exact_schema import FILES,load
from bain_paired_compensation import intake,evaluate,week,tests
def window(s):
    x=s.strip().casefold()
    if x in {"am","a.m.","morning"}:return "AM"
    if x in {"pm","p.m.","afternoon"}:return "PM"
    for fmt in ("%H:%M","%H:%M:%S","%I:%M %p","%I:%M:%S %p","%I:%M%p","%I:%M:%S%p"):
        try:
            t=dt.datetime.strptime(x,fmt).time()
            if dt.time(8,30)<=t<=dt.time(12):return "AM"
            if dt.time(13)<=t<=dt.time(17):return "PM"
        except ValueError:pass
    raise ValueError("time outside or not interpretable by documented observation windows")
def diagnose(txt,r):
    rr=csv.DictReader(io.StringIO(txt));v=list(rr);raw=co.defaultdict(set);canon=co.defaultdict(set);multi=co.defaultdict(set);dates=co.defaultdict(set);bad=co.Counter()
    for x in v:
        k=(x["R1_plots"],week(x["week"]))
        d=x["date"].strip();s=x["start_time"].strip()
        raw[k].add((d,s))
        try:w=window(s)
        except ValueError:bad[s]+=1;continue
        canon[k].add((d,w));multi[k,d,w].add(s);dates[k].add(d)
        x["start_time"]=w
    r["session_diagnosis"]={"raw_distribution":dict(co.Counter(map(len,raw.values()))),"date_window_distribution":dict(co.Counter(len(canon[k]) for k in raw)),"date_count_distribution":dict(co.Counter(len(dates[k]) for k in raw)),"multi_clock_labels_in_same_date_window":sum(len(v)>1 for v in multi.values()),"uninterpretable_rows":sum(bad.values()),"uninterpretable_distinct_clock_labels":len(bad),"date_window_keys":sum(map(len,canon.values())),"raw_keys":sum(map(len,raw.values()))}
    if bad or len(raw)!=60 or any(len(v)>6 for v in canon.values()):raise ValueError("documented observation-window support unresolved")
    out=io.StringIO();wr=csv.DictWriter(out,fieldnames=rr.fieldnames);wr.writeheader();wr.writerows(v)
    return out.getvalue()
def main():
    tests()
    assert window("08:30")=="AM" and window("1:15 PM")=="PM" and window("15:00:00")=="PM"
    r={"analysis":"mechanical source session-window diagnosis followed by fixed paired accounting","prior_stops_preserved":True,"model_fits":0}
    try:
        txt=load(FILES[0]);flower=load(FILES[1]);fixed=diagnose(txt,r)
        d=intake(fixed,flower,r);r.update(evaluate(d));r["status"]="ACCOUNTING_COMPLETE"
    except Exception as e:r.update(status="SOURCE_OR_ACCOUNTING_STOP",reason=type(e).__name__+": "+str(e)[:300])
    pathlib.Path("bain_session_window_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False))
    print("FINAL "+json.dumps(r,sort_keys=True,allow_nan=False),flush=True)
if __name__=="__main__":main()
