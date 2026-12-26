
// Appended research harness; all preceding implementation bytes are unchanged.
const fsH = await import('node:fs');
const casesH = JSON.parse(fsH.readFileSync(process.env.RESEARCH_INPUT!, 'utf8'));
const rowsH=[];
for(const x of casesH){
 let savedH:any=null;
 try{
  if(process.env.RESEARCH_VERSION==='rc2' && Object.keys(x.overrides).length){
   const dep=dependencyEntries(x.bundle.verificationProfile).find((d:any)=>d.id===Object.keys(x.overrides)[0]);
   const pathH=resolveDependencyPath(PROFILE_PACKAGE_ROOT,dep.path);savedH=[pathH,fsH.readFileSync(pathH)];fsH.writeFileSync(pathH,Buffer.from('bad-pin'));
  }
  const result=recompute(x.bundle,x.candidate,x.profileDigest,x.schema,new Set(x.missing),[],new Map(Object.entries(x.overrides).map(([k,v])=>[k,Buffer.from(v as string,'hex')])));
  rowsH.push({id:x.id,expected:x.expected,actual:result.recomputationStatus,result,match:result.recomputationStatus===x.expected});
 }catch(e){
  const actual=e instanceof GateRejection?'GATE_REJECTED':'RUNTIME_ERROR';
  rowsH.push({id:x.id,expected:x.expected,actual,result:{reasonCode:(e as any).reasonCode,evaluationPerformed:false},error:String(e),match:actual===x.expected});
 }finally{if(savedH)fsH.writeFileSync(savedH[0],savedH[1]);}
}
console.log('RESEARCH_MATRIX='+JSON.stringify(rowsH));
