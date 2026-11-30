// Independent donor-pool × forest structure core. No source download, no historical scorer.
export const makeCore = function core() {
  function solve(a,b) {
    let m=a.map((r,i)=>[...r,b[i]]), n=b.length;
    for(let i=0;i<n;i++){let k=i;for(let j=i+1;j<n;j++)if(Math.abs(m[j][i])>Math.abs(m[k][i]))k=j;[m[k],m[i]]=[m[i],m[k]];
      if(Math.abs(m[i][i])<1e-12)throw Error("singular");let d=m[i][i];m[i]=m[i].map(v=>v/d);
      for(let j=0;j<n;j++)if(j!==i){let f=m[j][i];m[j]=m[j].map((v,k)=>v-f*m[i][k]);}}
    return m.map(r=>r[n]);
  }
  function fit(rows,keys,lambda=1) {
    const counts={};for(const r of rows)counts[r.region]=(counts[r.region]||0)+1;
    const w=rows.map(r=>1/counts[r.region]), sw=w.reduce((a,b)=>a+b,0);
    const mean=keys.map(k=>rows.reduce((s,r,i)=>s+w[i]*r[k],0)/sw);
    const sd=keys.map((k,j)=>Math.sqrt(rows.reduce((s,r,i)=>s+w[i]*(r[k]-mean[j])**2,0)/sw)||1);
    const x=r=>[1,...keys.map((k,j)=>(r[k]-mean[j])/sd[j])];
    const p=keys.length+1, a=Array.from({length:p},()=>Array(p).fill(0)),b=Array(p).fill(0);
    rows.forEach((r,i)=>{let z=x(r);for(let j=0;j<p;j++){b[j]+=w[i]*z[j]*r.y;for(let k=0;k<p;k++)a[j][k]+=w[i]*z[j]*z[k];}});
    for(let j=1;j<p;j++)a[j][j]+=lambda;
    const coef=solve(a,b);return r=>x(r).reduce((s,v,i)=>s+v*coef[i],0);
  }
  function evaluate(rows,envKeys=[],lambda=1) {
    if(!Number.isFinite(lambda)||lambda<=0)throw Error("bad lambda");
    const keys=["structure","pool",...envKeys], extended=[...keys,"interaction"];
    if(new Set(extended).size!==extended.length)throw Error("duplicate features");
    const groups=[...new Set(rows.map(r=>r.region))].sort();
    if(groups.length<5)throw Error("at least five source regions");
    const clean=rows.map(r=>({...r,interaction:r.structure*r.pool}));
    for(const r of clean)if(![r.y,...extended.map(k=>r[k])].every(Number.isFinite))throw Error("nonfinite data");
    const folds=groups.map(region=>{
      const train=clean.filter(r=>r.region!==region),test=clean.filter(r=>r.region===region);
      if(test.length<10)throw Error("at least ten target plots per region");
      const p0=fit(train,keys,lambda),p1=fit(train,extended,lambda);
      const loss=f=>test.reduce((a,r)=>a+(r.y-f(r))**2,0)/test.length;
      const m0=loss(p0),m1=loss(p1);
      return {region,n:test.length,m0,m1,gain:m0-m1,predictions:test.map(r=>[p0(r),p1(r)])};
    });
    const avg=k=>folds.reduce((s,r)=>s+r[k],0)/folds.length;
    return {regions:folds.length,positive:folds.filter(r=>r.gain>0).length,m0:avg("m0"),m1:avg("m1"),gain:avg("gain"),folds};
  }
  function poolIndex(donors) {
    if(donors.length<10)throw Error("minimum ten donor plots");
    const freq={};
    for(const site of donors){if(!site.length)throw Error("empty donor");
      for(const g of site){if(typeof g!=="string"||!g)throw Error("missing guild");freq[g]=(freq[g]||0)+1/(site.length*donors.length);}}
    return 1-Object.values(freq).reduce((s,p)=>s+p*p,0);
  }
  function localFD(guilds) {
    if(guilds.length<2)throw Error("fewer than two detected trait-known taxa");
    const c={};for(const g of guilds){if(typeof g!=="string"||!g)throw Error("missing guild");c[g]=(c[g]||0)+1;}
    let n=guilds.length;return 1-Object.values(c).reduce((s,v)=>s+v*(v-1),0)/(n*(n-1));
  }
  function synthetic() {
    // Deterministic known-truth regression fixtures. Outcome is a continuous FD-like score, not empirical beetles.
    const rows=[];for(let r=0;r<12;r++){
      const counts=Array.from({length:10},()=>Array.from({length:10},(_,j)=>j<(r%10+1)?"canopy":"other"));
      const pool=poolIndex(counts);
      for(let i=0;i<20;i++){const structure=(i-9.5)/9.5,env=Math.cos(i*Math.PI/5);
        rows.push({region:String(r),structure,pool,env,y:0.45+0.12*pool+0.01*structure+0.45*structure*pool+0.02*env});}}
    const a=evaluate(rows,["env"],0.01);
    const nullRows=rows.map(r=>({...r,y:0.45+0.12*r.pool+0.01*r.structure+0.02*r.env}));
    const b=evaluate(nullRows,["env"],0.01);
    const altered=rows.map(r=>r.region==="0"?{...r,y:r.y+0.123}:r);
    const c=evaluate(altered,["env"],0.01);
    const f=x=>x.folds.find(r=>r.region==="0").predictions;
    if(!(a.gain>0.0001&&a.positive>=10&&Math.abs(b.gain)<1e-6&&JSON.stringify(f(a))===JSON.stringify(f(c))))throw Error("synthetic failed");
    if(localFD(["a","b"])!==1||localFD(["a","a"])!==0||Math.abs(poolIndex(Array(10).fill(["a","b"]))-0.5)>1e-12)throw Error("FD test");
    return {tests_passed:["guild diversity known truth","positive interaction","additive null","held-region target-response leakage"],positive:{regions:a.regions,m0:a.m0,m1:a.m1,gain:a.gain,positive:a.positive},null:{regions:b.regions,m0:b.m0,m1:b.m1,gain:b.gain,positive:b.positive}};
  }
  return {evaluate,poolIndex,localFD,synthetic};
};
if (process.argv.includes('--test')) console.log(JSON.stringify(makeCore().synthetic(),null,2));
