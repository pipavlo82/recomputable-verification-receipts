// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.28;
import {Test} from "forge-std/Test.sol";
import {IACCFStatements} from "../assets/erc-8523/contracts/interfaces/IACCFStatements.sol";
import {ACCFTypes as T} from "../assets/erc-8523/contracts/interfaces/ACCFTypes.sol";

/// Replay the distributed allocations in a fresh VM with no source fixture setup.
contract StateReplay is Test {
    function observe(string memory selection,string memory allocation) internal returns(bytes memory actual,bytes memory expected) {
        string memory j=vm.readFile(string.concat("deployments/lab-",selection,".json"));
        vm.loadAllocs(string.concat("deployments/allocation-",allocation,".json"));
        bytes memory context=vm.parseJsonBytes(j,".context");
        (uint chain,uint height,uint48 at,address units,address profiles,address statements,bytes32 unitCode,bytes32 profileCode,bytes32 statementCode)=abi.decode(context,(uint,uint,uint48,address,address,address,bytes32,bytes32,bytes32));
        vm.chainId(chain);vm.roll(height);vm.warp(at);
        require(units.codehash==unitCode && profiles.codehash==profileCode && statements.codehash==statementCode,"registry runtime");
        (bytes32 unit,bytes32 policy)=abi.decode(vm.parseJsonBytes(j,".unit"),(bytes32,bytes32));
        T.Evaluation memory e=IACCFStatements(statements).evaluate(unit,policy);
        actual=abi.encode(e.overall,e.axes,e.cellComplete,e.baseline,e.stateAccepted,e.state,e.flags,e.timepoint,e.open,e.receipt);
        expected=vm.parseJsonBytes(j,".oracle");
    }
    function testAllRecordedAllocations() public {
        string[] memory cases=vm.parseJsonStringArray(vm.readFile("deployments/replay-names.json"),".cases");
        for(uint i;i<cases.length;++i){
            uint snap=vm.snapshotState();
            (bytes memory actual,bytes memory expected)=observe(cases[i],cases[i]);
            assertEq(actual,expected,cases[i]);
            require(vm.revertToState(snap));
        }
    }
    function testAdjacentStateChangesNativeResult() public {
        (bytes memory actual,bytes memory expected)=observe("live-support","live-lapsed");
        require(keccak256(actual)!=keccak256(expected),"substituted dynamic source ignored");
    }
}
