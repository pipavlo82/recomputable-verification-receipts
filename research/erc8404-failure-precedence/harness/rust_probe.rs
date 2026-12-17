
#[cfg(test)]
mod research_precedence {
 use super::*;
 #[test]
 fn replay_combined() {
  let input=fs::read(env::var("RESEARCH_INPUT").unwrap()).unwrap();
  let rows:serde_json::Value=serde_json::from_slice(&input).unwrap();let mut outputs=Vec::new();
  for x in rows.as_array().unwrap(){
   let id=x["id"].as_str().unwrap();
   if id.contains("dependency") || id.starts_with("malformed") {
    outputs.push(json!({"id":id,"actual":"NOT_APPLICABLE","explanation":"Unchanged typed recompute helper has no dependency context or malformed-envelope ingress; no fictitious adapter added"}));continue;
   }
   let r=&x["bundle"]["receipt"];
   let receipt=Receipt{claim_digest:r["claimDigest"].as_str().unwrap().to_owned(),evidence_set_digest:r["evidenceSetDigest"].as_str().unwrap().to_owned(),profile_digest:r["verificationProfileDigest"].as_str().unwrap().to_owned(),outcome:r["outcome"].as_str().unwrap().to_owned(),reason_code:r["reasonCode"].as_str().unwrap().to_owned(),result_digest:r["resultDigest"].as_str().unwrap().to_owned()};
   let c=parse_json(&x["candidate"].to_string()).unwrap();
   match recompute(&receipt,&c,x["profileDigest"].as_str().unwrap()){
    Ok(v)=>outputs.push(json!({"id":id,"actual":v.status,"evaluationPerformed":v.evaluated,"verificationOutcome":v.outcome,"reasonCode":v.reason})),
    Err(e)=>outputs.push(json!({"id":id,"actual":"REVIEWER_ERROR_RETURN","error":e,"evaluationPerformed":"NOT_REPORTED"}))
   }
  }
  println!("RESEARCH_MATRIX={}",serde_json::to_string(&outputs).unwrap());
 }
}
