#!/usr/bin/env python3
"""Standalone long-table source semantics, never joins the unmatched wide matrix."""
import csv,io,json,pathlib,re
from lettenmaier_12year_source_log_method_gate import M,get_source,original_log_metadata
from lettenmaier_12year_author_code_source_identity import CODE_FILES,get_code

def main():
    q={"status":"SOURCE_INTAKE","wide_matrix_opened":False,"prior_scores_recomputed":False,"biological_effects_scored":0}
    try:
        raw=get_source(*M["raw"])
        q["metadata"]=original_log_metadata(raw)
        h=next(csv.reader(io.StringIO(raw.decode("utf-8-sig")),delimiter=";"))
        q["long_header"]=h
        texts={k:get_code(k,*v) for k,v in CODE_FILES.items()}
        # Only author code that establishes source parsing and aggregation.
        q["source_methods"]={}
        for k,t in texts.items():
            lines=t.splitlines()
            hits=[i for i,l in enumerate(lines) if re.search(r"Beetle_Data_JAE|read\.csv2?\(|group_by\(|summari[sz]e\(|aggregate\(|count\(|pivot_wider\(|rowsum\(",l,re.I)]
            take=set(j for i in hits for j in range(max(0,i-1),min(len(lines),i+5)))
            q["source_methods"][k]=[{"line":i+1,"text":lines[i][:400]} for i in sorted(take)][:120]
        q["status"]="STANDALONE_LONG_SOURCE_SEMANTICS_RECEIPT"
    except Exception as e:q["status"]="SOURCE_OR_SCHEMA_STOP";q["reason"]=type(e).__name__+": "+str(e)[:500]
    pathlib.Path("lettenmaier_long_host_breadth_admission.json").write_text(json.dumps(q,indent=2))
    print(json.dumps(q,sort_keys=True))
if __name__=="__main__":main()
