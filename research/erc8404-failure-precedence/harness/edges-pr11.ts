
const inputE=JSON.parse(readFileSync(process.env.RESEARCH_EDGES!,'utf8'));const rowsE=[];
for(const x of inputE){let actual:any,error:any=null;try{
 if(x.kind==='parse')actual=canonicalJson(parseJsonBytes(Buffer.from(x.hex,'hex')));
 else if(x.kind==='schema'){requireSchema(x.value,loadJson(resolve(PACKAGE,'rvr.schema.json')),x.pointer);actual='ACCEPT';}
 else actual=normalizeEvidenceSet(x.value).members.map((m:any)=>m.id);
}catch(e){actual='REJECT';error=String(e);}
rowsE.push({id:x.id,expected:x.expected,actual,error,match:JSON.stringify(actual)===JSON.stringify(x.expected)});}
console.log('EDGE_MATRIX='+JSON.stringify(rowsE));
