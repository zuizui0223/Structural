#!/usr/bin/env python3
"""Audit explicit source Saproxylic flags, then a single clearly labeled scope sensitivity."""
import collections,csv,io,json,pathlib,sys
from belongdead_observed_composition_transfer import get_original,parse,evaluate,test as transfer_test

# Only unambiguous literal language. Numeric/opaque author codes require a
# separate author definition, never infer from count matching.
YES={"yes","true","ja","saproxylic"}
NO={"no","false","nein","non-saproxylic","non saproxylic","nonsaproxylic"}
def classify(flag):
    flag=flag.strip().casefold()
    return "yes" if flag in YES else "no" if flag in NO else None
def audit(raw,report):
    parse(raw,report)  # checksum and original physical identity invariants; no earlier outcome rescoring
    rd=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""))
    if "Saproxylic" not in rd.fieldnames:raise ValueError("source Saproxylic field unavailable")
    vocab=collections.Counter();adult=collections.Counter();taxa=collections.defaultdict(set)
    states=collections.defaultdict(set);cells=collections.defaultdict(collections.Counter)
    for r in rd:
        flag=r["Saproxylic"].strip()
        vocab[flag]+=1;adult[flag]+=int(float(r["NumberAdults"]));taxa[flag].add(r["SpeciesID"].strip())
        s=r["SpeciesID"].strip()
        states[s].add(classify(flag))
        if classify(flag)=="yes":
            k=tuple(r[x].strip() for x in ["Exploratory","CollectionYear","Traptype","PlotID","TreeSpecies"])
            cells[k][s]+=int(float(r["NumberAdults"]))
    report["flag_vocabulary"]={k:{"rows":n,"recorded_adults":adult[k],"literal_taxon_labels":len(taxa[k]),"explicit_semantic_class":classify(k)} for k,n in sorted(vocab.items())}
    report["taxon_labels_with_conflicting_or_unknown_flag"]=sum(len(s)>1 or None in s for s in states.values())
    report["explicit_positive_flag_cells"]=len(cells)
    if any(classify(k) is None for k in vocab) or report["taxon_labels_with_conflicting_or_unknown_flag"] or not cells or not any(classify(k)=="no" for k in vocab):
        report["status"]="SOURCE_FLAG_SEMANTICS_OR_CONFLICT_HOLD"
        return
    report["primary_taxon_equal_scope_sensitivity"]=evaluate(cells)
    report["secondary_adult_weighted_scope_sensitivity"]=evaluate(cells,True)
    report["status"]="DESCRIPTIVE_SCOPE_SENSITIVITY_COMPLETE"
def test():
    assert classify("Yes")=="yes" and classify("non-saproxylic")=="no" and classify("0") is None and classify("1") is None
    transfer_test()
if __name__=="__main__":
    if "--test" in sys.argv:test()
    else:
        r={"status":"SOURCE_INTAKE","analysis_type":"post_outcome_saproxylic_scope_sensitivity","raw_rows_exported":False,"original_result_readjudicated":False}
        try:audit(get_original(),r)
        except Exception as e:r["status"]="SOURCE_OR_SCHEMA_STOP";r["reason"]=type(e).__name__+": "+str(e)[:500]
        pathlib.Path("belongdead_saproxylic_scope_receipt.json").write_text(json.dumps(r,indent=2))
        print(json.dumps(r,sort_keys=True))
