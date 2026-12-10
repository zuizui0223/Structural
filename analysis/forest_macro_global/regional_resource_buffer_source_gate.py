#!/usr/bin/env python3
"""Response-blind intake of Dominguez-Garcia et al. 2026 Zenodo v3."""
import collections,csv,hashlib,io,json,pathlib,re,sys,urllib.request,zipfile
URL="https://zenodo.org/records/17362189/files/Sup_CODE_Resubmission.zip?download=1"
MD5="7243776b1fd8f2b9340321be5e7a4185"
MAX=12_000_000
SAFE_EXT={".csv",".tsv",".txt",".tab"}
def digest(x):return hashlib.sha256(x).hexdigest()
def read_archive(raw):
    if hashlib.md5(raw).hexdigest()!=MD5:raise ValueError("original archive MD5 mismatch")
    return inventory(raw)
def inventory(raw):
    out=[]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=set()
        for q in z.infolist():
            p=pathlib.PurePosixPath(q.filename)
            if p.is_absolute() or ".." in p.parts or q.filename in names:raise ValueError("unsafe or duplicate path")
            names.add(q.filename)
            if q.is_dir():continue
            row=dict(path=q.filename,size=q.file_size,crc=f"{q.CRC:08x}",extension=p.suffix.lower())
            # Only the first physical line of candidate textual tables, never data rows.
            ext=p.suffix.lower()
            if ext in SAFE_EXT and not any(k in p.name.casefold() for k in ["readme","license","licence"]):
                with z.open(q) as f:head=f.readline(16385)
                if len(head)>16384:row["header_status"]="too_long"
                else:
                    try:line=head.decode("utf-8-sig").strip("\r\n")
                    except UnicodeDecodeError:line=head.decode("latin-1").strip("\r\n")
                    # Do not export matrix headers (may contain taxa or site IDs), or
                    # headerless tables. Only a small allowlisted field vocabulary.
                    cells=max((next(csv.reader([line],delimiter=d)) for d in [",",";","\t"]),key=len)
                    fieldnames=[]
                    vocab=re.compile(r"^(?:x|id|site|siteid|plot|plotid|year|date|month|day|round|sampling|transect|event|plant|pollinator|insect|visitor|species|genus|family|taxon|abundance|count|frequency|freq|visits?|flowers?|floral|resource|interaction|effort|time|duration|weight|latitude|longitude|lat|lon|n|location|block|network|season|replicate|treatment|phenology|total|individual|cover|richness|number|name|code|area|observations?|samplinground|dayofyear|doy|h|lower|higher|timestamp|weather|temperature|precipitation|session|samplingdate|samplingtime|survey|observer|flowering|plantid|pollinatorid|flowerabundance|plantabundance|interactions|siteyear|plotyear|plantname|pollinatorname|scientificname|recordid|samplingid|sampleid|sample|speciesid|plant_species|pollinator_species|flower_abundance|plant_abundance|interaction_frequency|sampling_round|sampling_date|sampling_effort|site_id|plant_id|pollinator_id|species_id|visitation|individuals|flower_count|flower_counts|nflowers|nvisits|nbflowers|nbvisits|date_sampled|start_time|end_time|idplant|idpollinator|idsite|n_flowers|n_visits|interaction_count|plantsp|pollsp|sp|species1|species2|sp1|sp2|plant_taxon|pollinator_taxon|obs|nobs|value|site_name|year_id|site_year|plant_code|pollinator_code)$",re.I)
                    for j,c in enumerate(cells):
                        c=c.strip().strip('"')
                        if vocab.fullmatch(c):fieldnames.append([j,c])
                    row.update(header_sha256=digest(head),header_fields=len(cells),recognized_generic_fields=fieldnames,
                               header_status="generic_fields_only_no_other_labels")
            if ext in {".r",".rmd"}:
                # Author code is not executed. Export ONLY source-file literals
                # mentioned in read/import calls, plus counts of effort/flower terms.
                if q.file_size<=500_000:
                    b=z.read(q);s=b.decode("utf-8",errors="replace")
                    literals=sorted(set(re.findall(r"""["']([^"'\n]{1,220}\.(?:csv|tsv|txt|RData|rdata|rds|xlsx|xls))["']""",s,re.I)))
                    row.update(source_code_sha256=digest(b),file_literals=literals[:60],
                               effort_mentions=len(re.findall(r"effort|sampling.duration|transect|minutes|sampling.round",s,re.I)),
                               flower_mentions=len(re.findall(r"flower|floral|plant.abund",s,re.I)))
            out.append(row)
    return out
def tests():
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w") as z:
        z.writestr("a.csv","site,year,plant,flower_abundance,secret_taxon\nx,y,a,1,b\n")
        z.writestr("b.R",'x<-read.csv("a.csv")\n')
    q=inventory(b.getvalue());assert len(q)==2
    assert [4,"secret_taxon"] not in q[0]["recognized_generic_fields"]
    assert q[1]["file_literals"]==["a.csv"]
    assert "x,y,a" not in json.dumps(q)
    print("PASS archive inventory, header redaction, literal input discovery")
def main():
    tests()
    if "--test" in sys.argv:return
    r=dict(status="SOURCE_INTAKE",source_url=URL,original_data_rows_decoded=0,model_fits=0,ecological_effects=0)
    try:
        req=urllib.request.Request(URL,headers={"User-Agent":"Structural-resource-source-intake/1.0"})
        with urllib.request.urlopen(req,timeout=90) as f:raw=f.read(MAX+1)
        if len(raw)>MAX:raise ValueError("archive exceeds bound")
        q=read_archive(raw)
        r.update(status="ARCHIVE_SCHEMA_INVENTORY_COMPLETE",archive_bytes=len(raw),md5=MD5,sha256=digest(raw),members=q,extensions=dict(collections.Counter(x["extension"] for x in q)))
    except Exception as e:r.update(status="SOURCE_OR_SCHEMA_STOP",reason=type(e).__name__+": "+str(e)[:600])
    pathlib.Path("regional_resource_source_gate_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True))
    print("FINAL "+json.dumps(r,sort_keys=True),flush=True)
if __name__=="__main__":main()
