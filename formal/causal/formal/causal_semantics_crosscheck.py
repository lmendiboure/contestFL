#!/usr/bin/env python3
"""Executable BFS cross-check of the *intended* TLA+ causal abstraction.

This is intentionally NOT TLC and must never be reported as a TLA+ execution.
Checks finite-state safety, negative controls and non-stuttering acyclicity.
"""
from __future__ import annotations
from dataclasses import dataclass, replace
from collections import deque, Counter
from itertools import product, combinations
from pathlib import Path
import argparse, json

N = 2
TRUTH_ADMITTED = (True, False)
TRUTH_INCLUDED = (True, False)
KEYS = ('A0','A1','I0','I1','G')

@dataclass(frozen=True, slots=True)
class State:
    phase: str
    admitted: tuple[bool,...]
    included: tuple[int,...]
    av: tuple[int,...]
    iv: tuple[int,...]
    ip: tuple[int,...]
    apa: tuple[int,...]
    api: tuple[int,...]
    aginputs: frozenset[int]
    aggcorrect: bool
    frozen: frozenset[str]
    last_batch: frozenset[str]
    last_revised: frozenset[str]
    last_moot: frozenset[str]
    retries: int
    windows: int
    ever: frozenset[int]
    activated_later: frozenset[int]
    credit: int
    provisional: bool
    certified: bool
    finalized: int
    witnessed_activate: bool
    witnessed_deactivate: bool
    witnessed_moot: bool
    witnessed_fallback: bool


def initial_states():
    for adm in product((False,True), repeat=N):
        options = [(0,1) if a else (2,) for a in adm]
        for inc in product(*options):
            for good in (False,True):
                av = (1,)*N
                iv = tuple(1 if a else 0 for a in adm)
                active = frozenset(i for i,a in enumerate(adm) if a)
                yield State('Window',adm,inc,av,iv,iv, av,iv,active,good,
                            frozenset(),frozenset(),frozenset(),frozenset(),0,1,active,frozenset(),0,True,False,0,
                            False,False,False,False)


def active_keys(s):
    return frozenset(['A0','A1','G']+[f'I{i}' for i,a in enumerate(s.admitted) if a])


def bad_keys(s):
    ans=set()
    for i in range(N):
        if s.admitted[i] != TRUTH_ADMITTED[i]: ans.add(f'A{i}')
        if s.admitted[i] and ((not TRUTH_ADMITTED[i]) or s.included[i] != int(TRUTH_INCLUDED[i])):
            ans.add(f'I{i}')
    if not s.aggcorrect: ans.add('G')
    return frozenset(ans)


def binding_current(s):
    active=frozenset(i for i,a in enumerate(s.admitted) if a)
    return (s.aginputs == active and s.apa==s.av and s.api==s.iv and
            all(s.ip[i] == (s.av[i] if s.admitted[i] else 0) for i in range(N)))


def violations(s, budget, coverage, rebind, force_policy=False,allow_free=True,ignore_published=False):
    check = {
      'ActiveInclusionClosure':all((s.included[i]==2)==(not s.admitted[i]) for i in range(N)),
      'NoUnrelatedMoot':all(any(
          (m == 'G' and p.startswith(('A','I'))) or
          (m.startswith('I') and p == 'A'+m[1:]) for p in s.last_revised)
          for m in s.last_moot),
      'MootWasChallenged':s.last_moot <= s.last_batch,
      'SnapshotContainsActiveKeys':s.phase!='Snapshot' or s.frozen <= active_keys(s),
      'PublishedParentClosure':ignore_published or s.phase not in ('Window','Ready','Final') or binding_current(s),
      'NoStaleFinalization':s.phase!='Final' or binding_current(s),
      'NoProvisionalFinalization':s.phase!='Final' or not s.provisional,
      'AtMostOneFinalization':s.finalized<=1,
      'NoOpenSnapshotInFinal':s.phase not in ('Final','Abort') or not s.frozen,
      'RetryBound':s.retries<=budget,
      'WindowBound':s.windows<=1+budget+len(s.activated_later),
      'WindowAccounting':s.windows==1+s.retries+(len(s.activated_later)-s.credit if allow_free else 0),
      'StrictSharedWindowBound':allow_free or s.windows<=1+budget,
      'CreditBound':s.credit<=len(s.activated_later),
      'ActivationHistoryBound':s.activated_later<=s.ever,
      'NoUncoveredInvalidFinalization':(not coverage and not force_policy) or s.phase!='Final' or not bad_keys(s),
      'CertifiedIsTruthful':not s.certified or not bad_keys(s),
    }
    return [name for name,good in check.items() if not good]


def actions(s, budget, coverage, rebind,allow_free=True,enforce_final=True,reopen_on_publish=True):
    if s.phase=='Window':
        bad = bad_keys(s)
        if not coverage or not bad:
            yield 'CloseWindow', replace(s,phase='Ready',provisional=False)
        keys = tuple(sorted(active_keys(s)))
        for length in range(1,len(keys)+1):
            for items in combinations(keys,length):
                subset=frozenset(items)
                if not coverage or bad<=subset:
                    yield 'Freeze:'+','.join(items),replace(s,phase='Snapshot',frozen=subset,last_batch=subset,last_revised=frozenset(),last_moot=frozenset())
    elif s.phase=='Snapshot':
        admfix={i for i in range(N) if f'A{i}' in s.frozen and s.admitted[i]!=TRUTH_ADMITTED[i]}
        incfix={i for i in range(N) if i not in admfix and f'I{i}' in s.frozen and f'I{i}' in bad_keys(s)}
        pfix=bool(admfix or incfix)
        aggfix='G' in s.frozen and not s.aggcorrect and not pfix
        changed=pfix or aggfix
        newadm=tuple(TRUTH_ADMITTED[i] if i in admfix else s.admitted[i] for i in range(N))
        newinc=tuple((int(0) if TRUTH_ADMITTED[i] else 2) if i in admfix else
                     (int(TRUTH_INCLUDED[i]) if i in incfix else s.included[i]) for i in range(N))
        newav=tuple(s.av[i]+int(i in admfix) for i in range(N))
        newiv=tuple(0 if i in admfix else s.iv[i]+int(i in incfix) for i in range(N))
        newly=frozenset(i for i in admfix if TRUTH_ADMITTED[i] and i not in s.ever)
        revised=frozenset({f'A{i}' for i in admfix}|{f'I{i}' for i in incfix}|({'G'} if aggfix else set()))
        moot=frozenset({f'I{i}' for i in admfix if f'I{i}' in s.frozen}|
                       ({'G'} if pfix and 'G' in s.frozen else set()))
        yield 'ResolveSnapshot', replace(s,
          phase='Replace' if changed else 'Ready', admitted=newadm,included=newinc,
          av=newav,iv=newiv,aggcorrect=(False if pfix else True if aggfix else s.aggcorrect),
          ever=s.ever|newly, activated_later=s.activated_later|newly,
          credit=s.credit+(len(newly) if allow_free else 0),frozen=frozenset(),
          last_revised=revised,last_moot=moot,
          provisional=changed,
          witnessed_activate=s.witnessed_activate or bool(newly),
          witnessed_deactivate=s.witnessed_deactivate or any(not TRUTH_ADMITTED[i] for i in admfix),
          witnessed_moot=s.witnessed_moot or any(f'I{i}' in s.frozen or 'G' in s.frozen for i in admfix))
    elif s.phase=='Replace':
        for free in (False,True):
            if free and s.credit<=0:continue
            if not free and s.retries>=budget:continue
            options=[(0,1) if a else (2,) for a in s.admitted]
            for inc in product(*options):
                for good in (False,True):
                    iv=tuple((1 if s.iv[i]==0 else s.iv[i]+int(inc[i]!=s.included[i]))
                             if s.admitted[i] else 0 for i in range(N))
                    ip=tuple(s.av[i] if s.admitted[i] else 0 for i in range(N))
                    active=frozenset(i for i,a in enumerate(s.admitted) if a)
                    yield ('PublishFree' if free else 'PublishPaid'),replace(s,
                       phase='Window' if reopen_on_publish else 'Ready',included=inc,iv=iv,
                       ip=ip if rebind else s.ip,
                       apa=s.av if rebind else s.apa,
                       api=iv if rebind else s.api,
                       aginputs=active if rebind else s.aginputs,
                       aggcorrect=good,
                       retries=s.retries+int(not free),
                       credit=s.credit-int(free),windows=s.windows+1,
                       provisional=reopen_on_publish,certified=False)
        adm=TRUTH_ADMITTED
        inc=tuple(int(TRUTH_INCLUDED[i]) if adm[i] else 2 for i in range(N))
        av=tuple(s.av[i]+int(s.admitted[i]!=adm[i]) for i in range(N))
        iv=tuple((1 if s.iv[i]==0 else s.iv[i]+1) if adm[i] else 0 for i in range(N))
        ip=tuple(av[i] if adm[i] else 0 for i in range(N))
        yield 'CertifiedFallback', replace(s,phase='Ready',admitted=adm,included=inc,
                        av=av,iv=iv,ip=ip,apa=av,api=iv,
                        aginputs=frozenset(i for i,a in enumerate(adm) if a),
                        aggcorrect=True,ever=s.ever|frozenset(i for i,a in enumerate(adm) if a),
                        certified=True,provisional=False,witnessed_fallback=True)
        yield 'AbortRecovery', replace(s,phase='Abort',frozen=frozenset())
    elif s.phase=='Ready':
        if not s.provisional and (not enforce_final or binding_current(s)):
            yield 'Finalize',replace(s,phase='Final',finalized=s.finalized+1)


def explore(budget=1,coverage=True,rebind=True,max_states=700000,force_policy=False,allow_free=True,enforce_final=True,ignore_published=False,reopen_on_publish=True):
    roots=tuple(initial_states()); todo=deque(roots)
    seen=set(roots); pred={root:None for root in roots}; edges=0
    flags=Counter(); graph={}; terminals=Counter()
    while todo:
        s=todo.popleft()
        faults=violations(s,budget,coverage,rebind,force_policy,allow_free,ignore_published)
        if faults:
            path=[]; current=s
            while pred[current] is not None:
                parent, action=pred[current]; path.append(action); current=parent
            return {'pass':False,'violation':faults,'trace':list(reversed(path)),
                    'states':len(seen),'edges':edges}
        if s.phase in ('Abort','Final'):
            terminals[s.phase]+=1
        for k in ('witnessed_activate','witnessed_deactivate','witnessed_moot','witnessed_fallback'):
            if getattr(s,k):flags[k]+=1
        successors=[]
        for label,child in actions(s,budget,coverage,rebind,allow_free,enforce_final,reopen_on_publish):
            edges+=1; successors.append(child)
            if child not in seen:
                seen.add(child);pred[child]=(s,label);todo.append(child)
                if len(seen)>max_states:
                    return {'pass':None,'reason':'max_states reached','states':len(seen),'edges':edges}
        graph[s]=tuple(successors)
    # Stronger than needed for weak fairness: every nonterminal non-stuttering
    # transition graph is acyclic, hence an infinite behavior must stutter.
    indeg=Counter(); nt={s for s in seen if s.phase not in ('Abort','Final')}
    for s in nt:
        for child in graph[s]:
            if child in nt:indeg[child]+=1
    q=deque(s for s in nt if indeg[s]==0);removed=0
    while q:
        s=q.popleft();removed+=1
        for child in graph[s]:
            if child in nt:
                indeg[child]-=1
                if indeg[child]==0:q.append(child)
    return {'pass':True,'states':len(seen),'edges':edges,'nonterminal_acyclic':removed==len(nt),
            'nonterminal_states':len(nt),'terminal_states':dict(terminals),
            'witnesses':dict(flags),'scope':'independent Python BFS of same abstract semantics; not TLC'}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--budget',type=int,default=1)
    parser.add_argument('--output',default='')
    parser.add_argument('--truth-admitted',default='0',help='comma-separated client indices')
    parser.add_argument('--truth-included',default='0',help='comma-separated client indices')
    args=parser.parse_args()
    ta={int(x) for x in args.truth_admitted.split(',') if x.strip()}
    ti={int(x) for x in args.truth_included.split(',') if x.strip()}
    if not ta <= set(range(N)) or not ti <= ta: parser.error('invalid truth sets')
    TRUTH_ADMITTED=tuple(i in ta for i in range(N))
    TRUTH_INCLUDED=tuple(i in ti for i in range(N))
    result={
      'coverage':explore(args.budget,True,True),
      'contract_budget':explore(args.budget,True,True,allow_free=False),
      'no_coverage':explore(args.budget,False,True,force_policy=True),
      'broken_rebinding':explore(args.budget,True,False),
      'unchecked_roots':explore(args.budget,True,False,enforce_final=False,ignore_published=True),
      'no_reopen':explore(args.budget,True,True,force_policy=True,reopen_on_publish=False),
    }
    print(json.dumps(result,indent=2))
    if args.output:Path(args.output).write_text(json.dumps(result,indent=2)+'\n')
    if not result['coverage']['pass'] or not result['coverage']['nonterminal_acyclic'] or not result['contract_budget']['pass'] or not result['contract_budget']['nonterminal_acyclic']:
        raise SystemExit('model safety/liveness regression')
    if result['no_coverage']['pass'] or result['broken_rebinding']['pass'] or result['unchecked_roots']['pass'] or result['no_reopen']['pass']:
        raise SystemExit('expected counterexample not observed')
