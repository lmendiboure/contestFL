"""Experimental decision restart over immutable, already submitted updates.

Only the three-fault benchmark uses this contract variant. It does not change
ContestFL's original ABI or the contract used by the other policies.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = 'a0f9c03ba39e3ce92ce505e3b3b17c7f6a3c7c7e42da18efa5ee8339d42f567b'
EXTENSION = """
    mapping(uint256 => uint256) public sourceRound;
    mapping(uint256 => bool) public restarted;
    event ReusedSubmissions(uint256 indexed previous, uint256 indexed successor, uint256 source);

    function restartDecisions(uint256 previous, uint256 successor) external onlyCoordinator {
        Round storage p = rounds[previous];
        if (previous == 0 || successor == 0 || p.phase != Phase.ABORTED ||
            !p.statePublished || p.submissionCount != p.expectedSubmissions ||
            restarted[previous]) revert InvalidPhase();
        uint256 source = sourceRound[previous];
        if (source == 0) source = previous;
        uint256 duration = 2 * uint256(p.expectedSubmissions) + 32;
        if (duration < p.challengeBlocks) duration = p.challengeBlocks;
        _openRound(successor, p.expectedSubmissions, p.challengeBlocks, p.responseBlocks,
                   p.retryBudget, duration, p.replacementBlocks);
        restarted[previous] = true;
        sourceRound[successor] = source;
        rounds[successor].submissionCount = p.submissionCount;
        emit ReusedSubmissions(previous, successor, source);
    }
    function receiptSource(uint256 id) public view returns (uint256) {
        uint256 source = sourceRound[id];
        return source == 0 ? id : source;
    }
"""

def build_source():
    text = (ROOT/'contracts/ContestFLExperiment.sol').read_bytes()
    if hashlib.sha256(text).hexdigest() != BASE:
        raise ValueError('Review cached restart against the changed contract')
    s = text.decode().replace('contract ContestFLExperiment {','contract CachedRestart {' + EXTENSION)
    old = 'submissionHash[roundId][clientId] == bytes32(0)'
    if s.count(old) != 2:
        raise ValueError('Unexpected receipt checks')
    s = s.replace(old,'submissionHash[receiptSource(roundId)][clientId] == bytes32(0)')
    anchor = 'function publishInitialState('
    pos = s.index('        _installState(',s.index(anchor))
    return s[:pos]+'''        if (sourceRound[roundId] != 0 &&
            submissionRoot != rounds[sourceRound[roundId]].submissionRoot) revert InvalidArgument();
''' + s[pos:]

def deploy(w3, keys, output):
    from solcx import compile_standard
    from tools.deploy import send
    src = build_source()
    cfg = {'optimizer':{'enabled':True,'runs':200},'viaIR':True,'evmVersion':'london',
           'outputSelection':{'*':{'*':['abi','evm.bytecode.object']}}}
    compiled = compile_standard({'language':'Solidity','sources':{'CachedRestart.sol':{'content':src}},
                                 'settings':cfg},solc_version='0.8.24')
    abi = compiled['contracts']['CachedRestart.sol']['CachedRestart']
    factory = w3.eth.contract(abi=abi['abi'],bytecode=abi['evm']['bytecode']['object'])
    roles = [w3.eth.account.from_key(keys[n]).address for n in ('coordinator','resolver')]
    tx, rec = send(w3,keys['admin'],factory.constructor(*roles))
    output.mkdir(parents=True,exist_ok=True)
    (output/'CachedRestart.sol').write_text(src)
    (output/'cache_deployment.json').write_text(json.dumps(dict(address=rec.contractAddress,
        tx=tx, gas=rec.gasUsed,source_sha256=hashlib.sha256(src.encode()).hexdigest(),
        compiler='0.8.24',settings=cfg),indent=2))
    return w3.eth.contract(address=rec.contractAddress,abi=abi['abi'])

def reopen(ctx, previous, states, checkpoint):
    """Reuse the original client receipts, reissue all decision batches."""
    f = ctx.contract.functions
    key = ctx.keys['coordinator']
    ctx.sender.send_one(f.restartDecisions(previous.round_id,ctx.round_id),key,'restart_decisions')
    ctx.submission_metrics = previous.submission_metrics
    for start in range(0,ctx.clients,ctx.batch_size):
        end = start+ctx.batch_size
        ctx.sender.send_one(f.publishDecisions(ctx.round_id,ctx.data.client_ids[start:end],
                            list(states[start:end])),key,'decide')
    trees = ctx.data.trees(states)
    roots = tuple(t.root for t in trees)
    pub = ctx.sender.send_one(f.publishInitialState(ctx.round_id,*roots,checkpoint),key,'publish_initial')
    ctx.current_states,ctx.current_trees = list(states),trees
    ctx.current_checkpoint,ctx.initial_state_block = checkpoint,pub.block_number
