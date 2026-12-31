import Std

/-! Pure specification. `State` includes world, observer, controller memory and clock.
An event includes the command, release time, observations and any stop flag.
No claim about typechecking the C++ implementation or about a real vehicle. -/
namespace Storm

structure Stamp where
  latest : Int
  complete : Int
  delivered : Int
  health : Nat
  deriving DecidableEq, Repr

def fresh (s : Stamp) (k limit : Int) : Prop :=
  -90 ≤ s.latest ∧ s.latest ≤ s.complete ∧ s.complete ≤ s.delivered ∧
  s.delivered ≤ k ∧ k - s.latest ≤ limit ∧ 1 ≤ s.health ∧ s.health ≤ 3
instance (s : Stamp) (k l : Int) : Decidable (fresh s k l) := by unfold fresh; infer_instance

def group (s : Stamp) : Nat :=
  if ¬ fresh s 0 12 then 0
  else if s.health ≥ 3 ∧ -s.latest ≤ 6 then 1
  else if s.health ≥ 2 ∧ -s.latest ≤ 10 then 2
  else 3

def eligible (s : Stamp) (mask domain : Nat) : Bool :=
  decide (domain = 0 ∧ group s > 0 ∧ mask.testBit (group s - 1) = true)

theorem no_physical (s : Stamp) (mask domain : Nat) (h : domain ≠ 0) :
    eligible s mask domain = false := by simp [eligible, h]

theorem stale_closed (s : Stamp) (mask domain : Nat) (h : ¬ fresh s 0 12) :
    eligible s mask domain = false := by simp [eligible, group, h]

theorem delivered_before_use (s : Stamp) (k l raw : Int)
    (used : fresh s k l) (dep : raw ≤ s.latest) :
    raw ≤ s.complete ∧ s.complete ≤ s.delivered ∧ s.delivered ≤ k ∧ k-s.latest ≤ l := by
  unfold fresh at used
  omega

variable {State Event Input Packet Hidden : Type}

def choose (flag : Bool) (loc : State → Input → State × Event)
    (aug : State → Input → Packet → State × Event)
    (st : State) (i : Input) (p : Option Packet) : State × Event :=
  match flag, p with
  | true, some x => aug st i x
  | _, _ => loc st i

theorem rejected_step (flag : Bool) (loc : State → Input → State × Event)
    (aug : State → Input → Packet → State × Event) (s : State) (i : Input) :
    choose flag loc aug s i none = loc s i := by cases flag <;> rfl

-- The external input can be a whole deterministic weather function.
-- The state decides where to sample it and whether to stop.
def history (step : State → Input → State × Event) (stop : State → Bool)
    (s : State) : List Input → List Event × State
  | [] => ([],s)
  | i::is =>
    if stop s then ([],s) else
      let next := step s i
      let tail := history step stop next.1 is
      (next.2 :: tail.1,tail.2)

theorem same_history (left right : State → Input → State × Event)
    (stop : State → Bool) (same : ∀ s i, left s i = right s i)
    (xs : List Input) (s : State) :
    history left stop s xs = history right stop s xs := by
  induction xs generalizing s with
  | nil => rfl
  | cons i is ih =>
    simp only [history, same, ih]

theorem fallback_through_termination
    (loc : State → Input → State × Event)
    (aug : State → Input → Packet → State × Event)
    (supply : State → Input → Option Packet)
    (stop : State → Bool) (xs : List Input) (s : State)
    (flag : Bool) (closed : flag = false) :
    history (fun st i => choose flag loc aug st i (supply st i)) stop s xs =
      history loc stop s xs := by
  apply same_history
  intro st i
  subst flag
  rfl

-- Observational noninterference. Only a projection of delivered observations
-- enters the transition. Any different hidden labels or future suffix are allowed.
theorem causal_prefix (project : Hidden → Input)
    (step : State → Input → State × Event) (stop : State → Bool)
    (xs ys : List Hidden) (s : State) (k : Nat)
    (auth : (xs.take k).map project = (ys.take k).map project) :
    history (fun st h => step st (project h)) stop s (xs.take k) =
    history (fun st h => step st (project h)) stop s (ys.take k) := by
  have reduce (w : List Hidden) (t : State) :
      history (fun st h => step st (project h)) stop t w =
        history step stop t (w.map project) := by
    induction w generalizing t with
    | nil => rfl
    | cons a as ih => simp only [history, List.map_cons, ih]
  rw [reduce,reduce,auth]

def bit (a : Bool) : Nat := if a then 1 else 0
def hits (x : List (Bool × Bool)) (p : Bool → Bool → Bool) : Nat :=
  (x.map fun a => bit (p a.1 a.2)).sum

theorem pairs (x : List (Bool × Bool)) :
    hits x (fun _ c => c) + hits x (fun a c => a && !c) =
    hits x (fun a _ => a) + hits x (fun a c => !a && c) ∧
    hits x (fun a c => a && c) + hits x (fun a c => a && !c) +
    hits x (fun a c => !a && c) + hits x (fun a c => !a && !c) = x.length := by
  induction x with
  | nil => simp [hits]
  | cons hd tl ih =>
    rcases hd with ⟨a,c⟩
    cases a <;> cases c <;> simp [hits,bit] at * <;> omega

theorem decomposition (a b c : Int) : c - a = (c - b) + (b - a) := by omega

-- Direct transfer and conservative transfer allowance. Counts/probabilities
-- use the SAME scale. The confidence events and coupling are hypotheses.
theorem transfer (p ds dr low q scale : Int)
    (hq : 0 ≤ q) (hs : q ≤ scale)
    (hl : low ≤ ds) (hp : ds ≤ p)
    (kept : (p + ds) * (scale - q) ≤ (p + dr) * scale) :
    low * scale - (p + low) * q ≤ dr * scale ∧
    (ds - dr) * scale ≤ (p + ds) * q ∧ (p + ds) * q ≤ (p + p) * q := by
  have h := Int.mul_le_mul_of_nonneg_right (Int.add_le_add_left hl p) (show 0 ≤ scale - q by omega)
  have j := Int.mul_le_mul_of_nonneg_right (Int.add_le_add_left hp p) hq
  simp only [Int.mul_sub,Int.add_mul,Int.sub_mul] at *
  omega

-- Integer fixed point. good and bad are signed conditional gains, g and
-- -c their bounds. `miss` can be any value up to the certified upper limit.
theorem trust_gain (scale miss alpha good bad g c penalty margin : Int)
    (hm : 0 ≤ miss) (ha : miss ≤ alpha) (hs : alpha ≤ scale)
    (hg : g ≤ good) (hc : -c ≤ bad) (nonneg : 0 ≤ g+c)
    (accepted : (scale-alpha)*g > alpha*c + scale*(margin+penalty)) :
    (scale-miss)*good + miss*bad - scale*penalty > scale*margin := by
  have t := Int.mul_le_mul_of_nonneg_left hg (show 0 ≤ scale-miss by omega)
  have b := Int.mul_le_mul_of_nonneg_left hc hm
  have a := Int.mul_le_mul_of_nonneg_right ha nonneg
  simp only [Int.sub_mul,Int.mul_add,Int.mul_neg] at *
  omega

-- A separately checked strike limit cannot be waived by a high catch gain.
def clear (s alpha g c b m risk cap : Nat) : Bool :=
  decide (alpha ≤ s ∧ risk ≤ cap ∧ (s-alpha)*g > alpha*c + s*(m+b))

theorem refuse (s alpha g c b m risk cap : Nat)
    (h : risk > cap ∨ (s-alpha)*g ≤ alpha*c + s*(m+b)) :
    clear s alpha g c b m risk cap = false := by
  simp only [clear, decide_eq_false_iff_not]
  omega

end Storm
#print axioms Storm.no_physical
#print axioms Storm.stale_closed
#print axioms Storm.delivered_before_use
#print axioms Storm.rejected_step
#print axioms Storm.same_history
#print axioms Storm.fallback_through_termination
#print axioms Storm.causal_prefix
#print axioms Storm.pairs
#print axioms Storm.decomposition
#print axioms Storm.transfer
#print axioms Storm.trust_gain
#print axioms Storm.refuse
