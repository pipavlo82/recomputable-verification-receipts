// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.28;
import {ACCFBase} from "./ACCFBase.sol";
import {ACCFAdaptersTest} from "./ACCFAdapters.t.sol";
import {ASFTypes} from "./vendor/erc-8468/ASFTypes.sol";
import {ACCFTypes as T} from "../assets/erc-8523/contracts/interfaces/ACCFTypes.sol";
import {IACCFEvidenceAdapter} from "../assets/erc-8523/contracts/interfaces/IACCFEvidenceAdapter.sol";

contract LabRead is IACCFEvidenceAdapter {
    uint8 public value;
    uint48 public until;
    function set(uint8 v, uint48 t) external { value=v; until=t; }
    function methodId() external pure returns(bytes32){return keccak256("lab-read");}
     function probe(address,bytes32,address,bytes32,bytes32) external view returns(T.ProbeStatus,uint48){
        require(value<3);return (T.ProbeStatus(value),until);
    }
}

contract ExternalExport is ACCFAdaptersTest {
    bytes32 u;
    modifier pickUnit() { u=unit; _; }

    function row(address a,uint i,bool live) internal returns(bytes memory){
        bytes32 id=statements.latestOf(u,profileId,a,i);
        if(id==0) return abi.encode(id,bytes(""));
        T.Statement memory s=statements.statementOf(id);
        T.EvidenceRef[] memory refs=statements.evidenceOf(id);
        bytes[] memory reads=new bytes[](refs.length);
        for(uint j;j<refs.length;++j){
            T.EvidenceRef memory r=refs[j];
            bool ok; bytes memory out;
            if(live){
                vm.prank(address(statements));
                (ok,out)=r.adapter.staticcall{gas:200000}(abi.encodeCall(IACCFEvidenceAdapter.probe,(address(units),u,r.source,r.recordId,r.commitment)));
            }
            reads[j]=abi.encode(r.adapter,r.source,r.recordId,r.commitment,r.dynamic,r.adapter.codehash,ok,out);
        }
        bytes memory record=abi.encode(s.unitId,s.profileId,s.assessor,s.axis,s.result,s.coverage,s.issuedAt,s.observedFrom,s.observedTo,s.validUntil,s.revokedAt,s.authorizationExpiry,s.dependencies,s.dependencyDigest,units.dependencyDigest(u,s.dependencies),s.methodId,s.evidenceHash,reads);
        return abi.encode(id,record);
    }
    function dump(string memory name) internal {
        T.Unit memory unit=units.unitOf(u);
        T.Profile memory pf=profiles.profileOf(profileId);
        T.Policy memory p=statements.policyOf(policyId);
        bytes memory context=abi.encode(block.chainid,block.number,block.timestamp,address(units),address(profiles),address(statements),address(units).codehash,address(profiles).codehash,address(statements).codehash);
        bytes memory viewInput=abi.encode(u,policyId,profileId,unit.manifestRoot,unit.descriptorHash,unit.boundaryVersion,unit.controlVersion,unit.authorizationRevision,unit.manifestVersion,unit.state,pf.baseline,pf.deprecated,pf.axisMasks);
        bytes[] memory rows=new bytes[](pf.count*p.assessors.length);
        for(uint k;k<p.assessors.length;++k) for(uint i;i<pf.count;++i) rows[k*pf.count+i]=row(p.assessors[k].assessor,i,p.liveEvidence);
        T.Evaluation memory e=statements.evaluate(u,policyId);
        string memory key="export";
        vm.serializeBytes(key,"context",context);
        vm.serializeBytes(key,"unit",viewInput);
        vm.serializeBytes(key,"policy",abi.encode(p));
        vm.serializeBytes(key,"rows",abi.encode(rows));
        string memory out=vm.serializeBytes(key,"oracle",abi.encode(e.overall,e.axes,e.cellComplete,e.baseline,e.stateAccepted,e.state,e.flags,e.timepoint,e.open,e.receipt));
        vm.writeJson(out,string.concat("deployments/lab-",name,".json"));
        vm.dumpState(string.concat("deployments/allocation-",name,".json"));
    }
    function testPos() public pickUnit {_assessAll(assessor,u);dump("complete");}
    function testMissing() public pickUnit {dump("missing");}
    function testNegative() public pickUnit {_issue(assessor,u,0,INFRA,T.Result.NotSatisfied);dump("negative-open");}
    function testRevoked() public pickUnit {bytes32 id=_issue(assessor,u,0,INFRA,T.Result.NotSatisfied);vm.prank(assessor);statements.revoke(id,keccak256("retracted"));dump("revoked-negative");}
    function testExpiry() public pickUnit {_assessAll(assessor,u);vm.warp(T0+90*DAY-1);dump("expiry-before");vm.warp(T0+90*DAY);dump("expiry-at");}
    function testRevision() public pickUnit {_assessAll(assessor,u);vm.prank(controller);units.setRecovery(u,stranger);dump("revision-changed");}
    function testGrantExpiry() public pickUnit {vm.prank(controller);units.setOperator(u,stranger,T.SCOPE_MANIFEST,T0+100);_assessAll(assessor,u);vm.warp(T0+100);dump("grant-at");vm.warp(T0+101);dump("grant-after");}
    function testWindow() public pickUnit {
        T.PolicyInput memory p=_policyInput(0,0,false);
        p.assessors=new T.AssessorRule[](1);p.assessors[0]=T.AssessorRule(assessor,7);
        p.windowLimits=new T.WindowLimit[](2);p.windowLimits[0]=T.WindowLimit(3,40);p.windowLimits[1]=T.WindowLimit(1,20);
        vm.prank(consumer);policyId=statements.registerPolicy(p);
        _assessAll(assessor,u);vm.warp(T0+20);dump("window-at");vm.warp(T0+21);dump("window-after");
    }
    function testPolicyAge() public pickUnit {
        T.PolicyInput memory p=_policyInput(0,0,false);p.maxAge=50;p.assessors=new T.AssessorRule[](1);p.assessors[0]=T.AssessorRule(assessor,7);
        vm.prank(consumer);policyId=statements.registerPolicy(p);_assessAll(assessor,u);
        vm.warp(T0+50);dump("age-at");vm.warp(T0+51);dump("age-after");
    }
    function testDynamic() public pickUnit {
        LabRead a=new LabRead();a.set(1,0);_assessAll(assessor,u);
        T.StatementInput memory s=_statement(u,0,INFRA,T.Result.Satisfied);
        s.refs=new T.EvidenceRef[](1);s.refs[0]=T.EvidenceRef(address(a),address(a),keccak256("row"),keccak256("expected"),true);
        vm.prank(assessor);statements.issue(s);dump("snapshot");
        policyId=_policy(assessor,0,0,true);dump("live-support");
        a.set(2,0);dump("live-lapsed");a.set(0,0);dump("live-unknown");
        a.set(1,T0);dump("live-expiry");a.set(3,0);dump("live-error");
        s.result=T.Result.NotSatisfied;vm.prank(assessor);statements.issue(s);a.set(1,0);dump("live-negative");
        policyId=_policy(assessor,0,0,false);dump("snapshot-negative");
    }
    function testConflict() public pickUnit {
        _assessAll(assessor,u);_assessAll(assessor2,u);_issue(assessor2,u,2,ECON,T.Result.NotSatisfied);
        policyId=_policy2(assessor,7,assessor2,7,1,0);dump("axis-conflict");
        policyId=_policy2(assessor,7,assessor2,7,1,1);dump("axis-priority");
        policyId=_policy2(assessor,7,assessor2,7,2,2);dump("require-unanimous");
    }
    function testNativeAdapters() public pickUnit {
        bytes32 att=_attest(bytes("alpha"),uint64(T0+60*DAY));
        bytes32 binding=_adopt(controller,ASF_SUBJECT);
        bytes32 root=_enroll(controller);
        T.EvidenceRef[] memory refs=new T.EvidenceRef[](3);
        refs[0]=T.EvidenceRef(address(adapter8419),address(kya),att,schemeId,true);
        refs[1]=T.EvidenceRef(address(adapter8468),address(bindings),binding,ASF_SUBJECT,true);
        refs[2]=T.EvidenceRef(address(adapter8490),address(meditation),adapter8490.recordIdOf(controller,1),root,true);
        _assessWith(0,16,refs);policyId=livePolicy;dump("native-three");
        vm.prank(controller);bindings.suspend(binding,ASFTypes.RESTRICT_FULL_STOP,keccak256("response"),keccak256("reason"));dump("native-suspended");
        vm.prank(controller);bindings.resume(binding,keccak256("resolved"));dump("native-resumed");
        vm.warp(T0+30*DAY);dump("native-overdue");
        vm.prank(issuer);kya.revoke(att,1);dump("native-revoked");
    }
}
