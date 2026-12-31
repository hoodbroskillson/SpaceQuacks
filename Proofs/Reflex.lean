import Std
set_option maxRecDepth 4096
set_option maxHeartbeats 4000000
set_option exponentiation.threshold 10000

/- Conditional results for the gate and a finite checker for the projections.
   The simulator, sample generator and empirical representativeness of the
   panel are independent premises. No equation here models a real rocket. -/
namespace Storm.Reflex

def available (n x y limit weak : Nat) : Bool :=
  decide (n = 6 ∧ y ≤ limit ∧ weak*weak ≤ x*x+y*y)

def pick {α : Type} (b : Bool) (ordinary extra : α) : α :=
  if b then extra else ordinary

theorem no_early_action (n x y lim low : Nat) (h : n < 6) :
    available n x y lim low = false := by
  simp only [available, decide_eq_false_iff_not]
  omega

theorem outside_limit (n x y lim low : Nat) (h : lim < y) :
    available n x y lim low = false := by
  simp only [available, decide_eq_false_iff_not]
  omega

theorem weak_signal (n x y lim low : Nat) (h : x*x+y*y < low*low) :
    available n x y lim low = false := by
  simp only [available, decide_eq_false_iff_not]
  omega

theorem closed_identity {α : Type} (normal other : α) :
    pick false normal other = normal := rfl

theorem same_observation (x y x' y' lim low : Nat) (hx : x = x') (hy : y = y') :
    available 6 x y lim low = available 6 x' y' lim low := by
  subst x'
  subst y'
  rfl

theorem no_change_without_use {α : Type} (flag : Bool) (a b : α) (h : pick flag a b ≠ a) :
    flag = true := by
  cases flag <;> simp_all [pick]

-- Both branches have the same past state, time base, observation interface
-- and deterministic next-step equations. This includes a stopped state.
def run {α : Type} (step : Bool → α → α) (decision : Bool) (x : α) : Nat → α
  | 0 => x
  | k+1 => step decision (run step decision x k)

theorem branch_equivalence {α : Type} (f g : Bool → α → α) (b : Bool) (x : α)
    (step : ∀ s, f b s = g b s) (ticks : Nat) :
    run f b x ticks = run g b x ticks := by
  induction ticks with
  | zero => rfl
  | succ k ih => simp only [run, ih, step]

-- Numerators for p=1/200. Removing a common power of 199 from the
-- cumulative numerator keeps the exact kernel computations small.
def coeff (n : Nat) : Nat → Nat
  | 0 => 1
  | k+1 => coeff n k * (n-k) / (k+1)

def partialSum (n : Nat) : Nat → Nat
  | 0 => 1
  | k+1 => 199 * partialSum n k + coeff n (k+1)

def charged (n k : Nat) := 4320 * partialSum n k * 199^(n-k)

theorem risk_cutoff_large :
    charged 8192 20 < 200^8192 ∧ 200^8192 < charged 8192 21 := by decide +kernel

theorem risk_cutoff_medium :
    charged 2048 0 < 200^2048 ∧ 200^2048 < charged 2048 1 := by decide +kernel

theorem short_panel_limit : 200^1024 < charged 1024 0 := by decide +kernel

#print axioms no_early_action
#print axioms outside_limit
#print axioms weak_signal
#print axioms closed_identity
#print axioms same_observation
#print axioms no_change_without_use
#print axioms branch_equivalence
#print axioms risk_cutoff_large
#print axioms risk_cutoff_medium
#print axioms short_panel_limit

def ensure (ok : Bool) (why : String) : IO Unit := do
  if !ok then throw <| IO.userError why

def parseRow (line : String) : IO (List Nat) := do
  let some row := (line.splitOn " ").mapM String.toNat? | throw <| IO.userError "Invalid reflex row"
  return row

def valid (v : Nat) : Bool := v == 1 || (v < 8 && v%2 == 0)
def newly (a b flag : Nat) : Nat := (decide (a/flag%2 = 0 ∧ b/flag%2 = 1)).toNat
end Storm.Reflex

open Storm.Reflex
def main (args : List String) : IO Unit := do
  let [path] := args | throw <| IO.userError "Expected reflex table"
  let rows ← IO.FS.lines path
  ensure (rows.size == 23559) "Incomplete reflex table"
  let [cap,low] ← parseRow rows[0]! | throw <| IO.userError "Invalid reflex rule"
  ensure (cap > 0 && cap ≤ 10000000000 && low ≤ 10000000000) "Parameter range"
  let mut pos := 1
  let mut calls := 0
  let mut panels := 0
  for n in #[8192,8192,2048,2048,2048,1024] do
    panels := panels+1
    let mut opened := 0
    let mut gain := 0
    let mut loss := 0
    let mut hit := 0
    let mut miss := 0
    for k in [:n] do
      let [panel,i,window,x,y,b,a,source,result] ← parseRow rows[pos]! |
        throw <| IO.userError "Invalid reflex columns"
      pos := pos+1
      ensure (panel == panels && i == k+1) "Reflex ordering"
      ensure ((window == 6 || window == 0) && valid a && valid source && valid result) "Reflex input range"
      let yes := available window x y cap low
      ensure (b == yes.toNat) "Reflex eligibility"
      ensure (result == pick yes a source) "Reflex fallback"
      opened := opened+b
      gain := gain+newly a result 1
      loss := loss+newly result a 1
      hit := hit+newly a result 2
      miss := miss+newly a result 4
    let record ← parseRow rows[pos]!
    pos := pos+1
    let safe := decide (charged n hit ≤ 200^n ∧ charged n miss ≤ 200^n)
    ensure (record == [panels,n,opened,gain,loss,hit,miss,safe.toNat]) "Reflex totals"
    calls := calls+opened
  IO.println s!"Lean reflex OK. 23552 measured decisions. {calls} used the extra action. {23552-calls} used the baseline."
