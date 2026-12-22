-------------------------- MODULE ContestFL_Causal --------------------------
EXTENDS Naturals, FiniteSets, TLC

\* A finite two-client instance of the abstract causal recovery protocol.
\* The model is NOT a Solidity model or a cryptographic verification model.
\* Semantics of a valid challenge and of a certified fallback are oracles.
CONSTANTS Clients, TruthAdmitted, TruthIncluded, RetryBudget, Coverage, RebindAll, AllowFreeActivation, EnforceParentAtFinal, ReopenOnPublish
ASSUME /\ Clients # {}
       /\ IsFiniteSet(Clients)
       /\ TruthAdmitted \subseteq Clients
       /\ TruthIncluded \subseteq TruthAdmitted
       /\ RetryBudget \in Nat
       /\ Coverage \in BOOLEAN
       /\ RebindAll \in BOOLEAN
       /\ AllowFreeActivation \in BOOLEAN
       /\ EnforceParentAtFinal \in BOOLEAN
       /\ ReopenOnPublish \in BOOLEAN

AKey(c) == <<"A", c>>
IKey(c) == <<"I", c>>
GKey == <<"G", "all">>
AKeys == {AKey(c) : c \in Clients}
IKeys == {IKey(c) : c \in Clients}
AllKeys == AKeys \cup IKeys \cup {GKey}

VARIABLES phase, admitted, included,
          admitVersion, includeVersion, includeParent,
          aggAdmitParent, aggIncludeParent, aggInputs, aggregateCorrect,
          frozen, lastBatch, lastRevised, lastMoot,
          retries, windows, everActive, activatedLater, freeCredits,
          provisional, certified, finalizedCount,
          sawActivation, sawDeactivation, sawMoot, sawFallback

vars == <<phase, admitted, included, admitVersion, includeVersion,
          includeParent, aggAdmitParent, aggIncludeParent, aggInputs,
          aggregateCorrect, frozen, lastBatch, lastRevised, lastMoot,
          retries, windows, everActive,
          activatedLater, freeCredits, provisional, certified,
          finalizedCount, sawActivation, sawDeactivation, sawMoot, sawFallback>>

Phases == {"Window", "Snapshot", "Replace", "Ready", "Final", "Abort"}
Terminal == {"Final", "Abort"}
Active == {c \in Clients : admitted[c]}
ActiveKeys == AKeys \cup {IKey(c) : c \in Active} \cup {GKey}
BadA == {AKey(c) : c \in {x \in Clients : admitted[x] # (x \in TruthAdmitted)}}
BadI == {IKey(c) : c \in {x \in Active :
                  (x \notin TruthAdmitted) \/ (included[x] # (IF x \in TruthIncluded THEN 1 ELSE 0))}}
BadG == IF aggregateCorrect THEN {} ELSE {GKey}
Bad == BadA \cup BadI \cup BadG
PolicyValid == Bad = {}

\* Bindings are populated on publication. An outdated root cannot be final.
BindingsCurrent ==
    /\ aggInputs = Active
    /\ aggAdmitParent = admitVersion
    /\ aggIncludeParent = includeVersion
    /\ \A c \in Clients :
        includeParent[c] = (IF admitted[c] THEN admitVersion[c] ELSE 0)

Init ==
    /\ phase = "Window"
    /\ admitted \in [Clients -> BOOLEAN]
    /\ included \in [Clients -> 0..2]
    /\ \A c \in Clients : (included[c] = 2) <=> ~admitted[c]
    /\ admitVersion = [c \in Clients |-> 1]
    /\ includeVersion = [c \in Clients |-> IF admitted[c] THEN 1 ELSE 0]
    /\ includeParent = [c \in Clients |-> IF admitted[c] THEN 1 ELSE 0]
    /\ aggAdmitParent = admitVersion
    /\ aggIncludeParent = includeVersion
    /\ aggInputs = Active
    /\ aggregateCorrect \in BOOLEAN
    /\ frozen = {}
    /\ lastBatch = {}
    /\ lastRevised = {}
    /\ lastMoot = {}
    /\ retries = 0
    /\ windows = 1
    /\ everActive = Active
    /\ activatedLater = {}
    /\ freeCredits = 0
    /\ provisional = TRUE
    /\ certified = FALSE
    /\ finalizedCount = 0
    /\ sawActivation = FALSE
    /\ sawDeactivation = FALSE
    /\ sawMoot = FALSE
    /\ sawFallback = FALSE

\* An invalid published key cannot pass an unchallenged window under C1.
\* The challenge set is frozen before any correction takes effect.
Freeze ==
    /\ phase = "Window"
    /\ \E s \in SUBSET ActiveKeys :
         /\ s # {}
         /\ (Coverage => Bad \subseteq s)
         /\ frozen' = s
         /\ lastBatch' = s
         /\ lastRevised' = {}
         /\ lastMoot' = {}
    /\ phase' = "Snapshot"
    /\ UNCHANGED <<admitted, included, admitVersion, includeVersion,
                    includeParent, aggAdmitParent, aggIncludeParent,
                    aggInputs, aggregateCorrect,
                    retries, windows, everActive, activatedLater, freeCredits, provisional,
                    certified, finalizedCount, sawActivation,
                    sawDeactivation, sawMoot, sawFallback>>

CloseWindow ==
    /\ phase = "Window"
    /\ (~Coverage \/ PolicyValid)
    /\ phase' = "Ready"
    /\ provisional' = FALSE
    /\ UNCHANGED <<admitted, included, admitVersion, includeVersion,
                    includeParent, aggAdmitParent, aggIncludeParent,
                    aggInputs, aggregateCorrect, frozen, lastBatch,
                    lastRevised, lastMoot, retries, windows, everActive, activatedLater, freeCredits,
                    certified, finalizedCount, sawActivation,
                    sawDeactivation, sawMoot, sawFallback>>

AdmFixed(c) == AKey(c) \in frozen /\ admitted[c] # (c \in TruthAdmitted)
IncFixed(c) == IKey(c) \in frozen /\ IKey(c) \in Bad /\ ~AdmFixed(c)
AnyParentFixed == \E c \in Clients : AdmFixed(c) \/ IncFixed(c)
AggFixed == GKey \in frozen /\ ~aggregateCorrect /\ ~AnyParentFixed
Changed == AnyParentFixed \/ AggFixed
NewAdmit(c) == IF AdmFixed(c) THEN (c \in TruthAdmitted) ELSE admitted[c]
NewInclude(c) ==
    IF AdmFixed(c) THEN
        (IF c \in TruthAdmitted THEN 0 ELSE 2)
    ELSE IF IncFixed(c) THEN (IF c \in TruthIncluded THEN 1 ELSE 0)
    ELSE included[c]
NewAV(c) == admitVersion[c] + (IF AdmFixed(c) THEN 1 ELSE 0)
NewIV(c) ==
    IF AdmFixed(c) THEN 0
    ELSE includeVersion[c] + (IF IncFixed(c) THEN 1 ELSE 0)
NewActivations == {c \in Clients : AdmFixed(c) /\ c \in TruthAdmitted
                                         /\ c \notin everActive}
RevisedKeys ==
    {AKey(c) : c \in {x \in Clients : AdmFixed(x)}} \cup
    {IKey(c) : c \in {x \in Clients : IncFixed(x)}} \cup
    (IF AggFixed THEN {GKey} ELSE {})
MootKeys ==
    {IKey(c) : c \in {x \in Clients : AdmFixed(x) /\ IKey(x) \in frozen}} \cup
    (IF AnyParentFixed /\ GKey \in frozen THEN {GKey} ELSE {})
Descendant(p, q) ==
    (\E c \in Clients : p = AKey(c) /\ q = IKey(c)) \/
    (p \in AKeys \cup IKeys /\ q = GKey)

ResolveSnapshot ==
    /\ phase = "Snapshot"
    /\ phase' = (IF Changed THEN "Replace" ELSE "Ready")
    /\ admitted' = [c \in Clients |-> NewAdmit(c)]
    /\ included' = [c \in Clients |-> NewInclude(c)]
    /\ admitVersion' = [c \in Clients |-> NewAV(c)]
    /\ includeVersion' = [c \in Clients |-> NewIV(c)]
    /\ aggregateCorrect' =
          IF AnyParentFixed THEN FALSE ELSE IF AggFixed THEN TRUE
          ELSE aggregateCorrect
    /\ everActive' = everActive \cup NewActivations
    /\ activatedLater' = activatedLater \cup NewActivations
    /\ freeCredits' = freeCredits + (IF AllowFreeActivation
                             THEN Cardinality(NewActivations) ELSE 0)
    \* Parenthesize the Boolean RHS: otherwise TLC can interpret the
    \* disjunction as a separate branch and leave the primed variable unset.
    /\ sawActivation' = (sawActivation \/ (NewActivations # {}))
    /\ sawDeactivation' = (sawDeactivation \/
            (\E c \in Clients : AdmFixed(c) /\ c \notin TruthAdmitted))
    /\ sawMoot' = (sawMoot \/ (\E c \in Clients :
            AdmFixed(c) /\ (IKey(c) \in frozen \/ GKey \in frozen)))
    /\ provisional' = (IF Changed THEN TRUE ELSE FALSE)
    /\ frozen' = {}
    /\ lastRevised' = RevisedKeys
    /\ lastMoot' = MootKeys
    /\ UNCHANGED <<lastBatch, includeParent, aggAdmitParent, aggIncludeParent,
                    aggInputs, retries, windows, certified, finalizedCount,
                    sawFallback>>

\* A newly admitted child gets its first version on publication.
Publish(free) ==
    /\ phase = "Replace"
    /\ IF free THEN freeCredits > 0 ELSE retries < RetryBudget
    /\ \E newInc \in [Clients -> 0..2] :
         /\ \A c \in Clients : (newInc[c] = 2) <=> ~admitted[c]
         /\ \E newCorrect \in BOOLEAN :
              LET newIV == [c \in Clients |->
                      IF ~admitted[c] THEN 0
                      ELSE IF includeVersion[c] = 0 THEN 1
                      ELSE includeVersion[c] + (IF newInc[c] # included[c]
                                                      THEN 1 ELSE 0)]
              IN /\ included' = newInc
                 /\ includeVersion' = newIV
                 /\ includeParent' = (IF RebindAll THEN [c \in Clients |->
                         IF admitted[c] THEN admitVersion[c] ELSE 0]
                         ELSE includeParent)
                 /\ aggAdmitParent' = (IF RebindAll THEN admitVersion
                                             ELSE aggAdmitParent)
                 /\ aggIncludeParent' = (IF RebindAll THEN newIV
                                               ELSE aggIncludeParent)
                 /\ aggInputs' = (IF RebindAll THEN Active ELSE aggInputs)
                 /\ aggregateCorrect' = newCorrect
    /\ phase' = (IF ReopenOnPublish THEN "Window" ELSE "Ready")
    /\ retries' = retries + (IF free THEN 0 ELSE 1)
    /\ freeCredits' = freeCredits - (IF free THEN 1 ELSE 0)
    /\ windows' = windows + 1
    /\ provisional' = ReopenOnPublish
    /\ certified' = FALSE
    /\ UNCHANGED <<admitted, admitVersion, frozen, lastBatch,
                    lastRevised, lastMoot, everActive,
                    activatedLater, finalizedCount, sawActivation,
                    sawDeactivation, sawMoot, sawFallback>>

NewTruthIV(c) == IF c \in TruthAdmitted THEN
                   (IF includeVersion[c] = 0 THEN 1 ELSE includeVersion[c] + 1)
                ELSE 0

CertifiedFallback ==
    /\ phase = "Replace"
    /\ admitted' = [c \in Clients |-> c \in TruthAdmitted]
    /\ included' = [c \in Clients |-> IF c \notin TruthAdmitted THEN 2
                         ELSE IF c \in TruthIncluded THEN 1 ELSE 0]
    /\ admitVersion' = [c \in Clients |-> admitVersion[c] +
                          (IF admitted[c] # (c \in TruthAdmitted) THEN 1 ELSE 0)]
    /\ includeVersion' = [c \in Clients |-> NewTruthIV(c)]
    /\ includeParent' = [c \in Clients |-> IF c \in TruthAdmitted
                          THEN admitVersion'[c] ELSE 0]
    /\ aggAdmitParent' = admitVersion'
    /\ aggIncludeParent' = includeVersion'
    /\ aggInputs' = TruthAdmitted
    /\ aggregateCorrect' = TRUE
    /\ everActive' = everActive \cup TruthAdmitted
    /\ sawFallback' = TRUE
    /\ phase' = "Ready"
    /\ provisional' = FALSE
    /\ certified' = TRUE
    /\ UNCHANGED <<frozen, lastBatch, lastRevised, lastMoot,
                    retries, windows, activatedLater,
                    freeCredits, finalizedCount, sawActivation,
                    sawDeactivation, sawMoot>>

AbortRecovery ==
    /\ phase = "Replace"
    /\ phase' = "Abort"
    /\ frozen' = {}
    /\ UNCHANGED <<lastBatch, lastRevised, lastMoot, admitted, included, admitVersion, includeVersion,
                    includeParent, aggAdmitParent, aggIncludeParent,
                    aggInputs, aggregateCorrect,
                    retries, windows, everActive, activatedLater, freeCredits, provisional,
                    certified, finalizedCount, sawActivation,
                    sawDeactivation, sawMoot, sawFallback>>

Finalize ==
    /\ phase = "Ready"
    /\ ~provisional
    /\ (~EnforceParentAtFinal \/ BindingsCurrent)
    /\ phase' = "Final"
    /\ finalizedCount' = finalizedCount + 1
    /\ UNCHANGED <<admitted, included, admitVersion, includeVersion,
                    includeParent, aggAdmitParent, aggIncludeParent,
                    aggInputs, aggregateCorrect, frozen, lastBatch,
                    lastRevised, lastMoot, retries, windows, everActive, activatedLater, freeCredits, provisional,
                    certified, sawActivation, sawDeactivation, sawMoot,
                    sawFallback>>

Next == \/ Freeze \/ CloseWindow \/ ResolveSnapshot
        \/ Publish(TRUE) \/ Publish(FALSE)
        \/ CertifiedFallback \/ AbortRecovery \/ Finalize
Spec == Init /\ [][Next]_vars /\ WF_vars(Next)

TypeOK ==
    /\ phase \in Phases
    /\ admitted \in [Clients -> BOOLEAN]
    /\ included \in [Clients -> 0..2]
    /\ admitVersion \in [Clients -> Nat]
    /\ includeVersion \in [Clients -> Nat]
    /\ includeParent \in [Clients -> Nat]
    /\ aggAdmitParent \in [Clients -> Nat]
    /\ aggIncludeParent \in [Clients -> Nat]
    /\ aggInputs \subseteq Clients
    /\ aggregateCorrect \in BOOLEAN
    /\ frozen \subseteq AllKeys
    /\ lastBatch \subseteq AllKeys
    /\ lastRevised \subseteq AllKeys
    /\ lastMoot \subseteq AllKeys
    /\ retries \in 0..RetryBudget
    /\ windows \in Nat
    /\ everActive \subseteq Clients
    /\ activatedLater \subseteq Clients
    /\ freeCredits \in Nat
    /\ provisional \in BOOLEAN
    /\ certified \in BOOLEAN
    /\ finalizedCount \in 0..1
    /\ sawActivation \in BOOLEAN
    /\ sawDeactivation \in BOOLEAN
    /\ sawMoot \in BOOLEAN
    /\ sawFallback \in BOOLEAN

ActiveInclusionClosure ==
    \A c \in Clients : (included[c] = 2) <=> ~admitted[c]
NoUnrelatedMoot == \A m \in lastMoot : \E p \in lastRevised : Descendant(p, m)
MootWasChallenged == lastMoot \subseteq lastBatch
SnapshotContainsActiveKeys ==
    phase = "Snapshot" => frozen \subseteq ActiveKeys
PublishedParentClosure ==
    (phase \in {"Window", "Ready", "Final"}) => BindingsCurrent
NoStaleFinalization == phase = "Final" => BindingsCurrent
NoProvisionalFinalization == phase = "Final" => ~provisional
AtMostOneFinalization == finalizedCount <= 1
NoOpenSnapshotInFinal == phase \in Terminal => frozen = {}
RetryBound == retries <= RetryBudget
WindowBound == windows <= 1 + RetryBudget + Cardinality(activatedLater)
CreditBound == freeCredits <= Cardinality(activatedLater)
ActivationHistoryBound == activatedLater \subseteq everActive
WindowAccounting ==
    windows = 1 + retries + (IF AllowFreeActivation
               THEN Cardinality(activatedLater) - freeCredits ELSE 0)
StrictSharedWindowBound == ~AllowFreeActivation => windows <= 1 + RetryBudget

\* Reachability witnesses: checking these as invariants should produce traces.
NeverSawActivation == ~sawActivation
NeverSawDeactivation == ~sawDeactivation
NeverSawMoot == ~sawMoot
NeverSawFallback == ~sawFallback
PolicySafety == phase = "Final" => PolicyValid
NoUncoveredInvalidFinalization ==
    (Coverage /\ phase = "Final") => PolicyValid
CertifiedIsTruthful == certified => PolicyValid
Termination == <>(phase \in Terminal)
=============================================================================
