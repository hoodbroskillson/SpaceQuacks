import Std

/- All claims concern five alternative contact settings for fixed saved
   trajectories. They make no assumptions about physical rail frequencies.
   The program below checks the integer projection of the same records. -/
namespace RailEnvelope

inductive Setting where
 | nominal | half | quarter | sliding | stiff
 deriving Repr, DecidableEq, Inhabited

open Setting

def prefer (f : Setting → Int) (x y : Setting) : Setting :=
  if f x ≤ f y then x else y

def least (f : Setting → Int) : Setting :=
  prefer f (prefer f (prefer f nominal half) (prefer f quarter sliding)) stiff

theorem prefer_le (f : Setting → Int) (x y : Setting) :
    f (prefer f x y) ≤ f x ∧ f (prefer f x y) ≤ f y := by
  unfold prefer
  split <;> omega

theorem minimum (f : Setting → Int) (s : Setting) : f (least f) ≤ f s := by
  have a := prefer_le f nominal half
  have b := prefer_le f quarter sliding
  have c := prefer_le f (prefer f nominal half) (prefer f quarter sliding)
  have d := prefer_le f (prefer f (prefer f nominal half) (prefer f quarter sliding)) stiff
  unfold least
  cases s <;> omega

structure Pair where
  a : Setting → Int
  f : Setting → Int

def delta (t : Pair) (s : Setting) : Int := t.f s - t.a s
def separate (t : Pair) : Int := t.f (least t.f) - t.a (least fun s => -(t.a s))
def shared (t : Pair) : Int := delta t (least (delta t))
def exposedF (t : Pair) : Int := t.f nominal - t.f (least t.f)
def exposedA (t : Pair) : Int := t.a (least fun s => -(t.a s)) - t.a nominal

theorem adverse_identity (t : Pair) :
    separate t = delta t nominal - exposedF t - exposedA t := by
  unfold separate delta exposedF exposedA
  omega

theorem charges_nonnegative (t : Pair) : 0 ≤ exposedF t ∧ 0 ≤ exposedA t := by
  have a := minimum t.f nominal
  have b := minimum (fun s => -(t.a s)) nominal
  unfold exposedF exposedA
  omega

theorem charge_pilot (t : Pair) (h : ∀ s, t.f s = 0 ∨ t.f s = 1) :
    exposedF t = 1 ↔ t.f nominal = 1 ∧ ∃ s, t.f s = 0 := by
  have a := h nominal
  have b := h (least t.f)
  unfold exposedF
  constructor
  · intro e
    exact ⟨by omega, least t.f, by omega⟩
  · rintro ⟨_,s,hs⟩
    have e := minimum t.f s
    omega

theorem charge_baseline (t : Pair) (h : ∀ s, t.a s = 0 ∨ t.a s = 1) :
    exposedA t = 1 ↔ t.a nominal = 0 ∧ ∃ s, t.a s = 1 := by
  have a := h nominal
  have b := h (least fun s => -(t.a s))
  unfold exposedA
  constructor
  · intro e
    exact ⟨by omega, least (fun s => -(t.a s)), by omega⟩
  · rintro ⟨_,s,hs⟩
    have e := minimum (fun i => -(t.a i)) s
    omega

theorem separated_lower (t : Pair) (u v : Setting) :
    separate t ≤ t.f u - t.a v := by
  have a := minimum t.f u
  have b := minimum (fun s => -(t.a s)) v
  unfold separate
  omega

theorem shared_lower (t : Pair) (s : Setting) : shared t ≤ delta t s :=
  minimum (delta t) s

def total (f : Pair → Int) : List Pair → Int
  | [] => 0
  | t :: ts => f t + total f ts

theorem total_mono (f g : Pair → Int) (h : ∀ t, f t ≤ g t) (xs : List Pair) :
    total f xs ≤ total g xs := by
  induction xs with
  | nil => simp [total]
  | cons t ts ih =>
    have v := h t
    simp only [total]
    omega

def fixed (xs : List Pair) (s : Setting) := total (fun t => delta t s) xs
def common (xs : List Pair) := fixed xs (least (fixed xs))

theorem paired_min (xs : List Pair) (choose : Pair → Setting) :
    total shared xs ≤ total (fun t => delta t (choose t)) xs :=
  total_mono _ _ (fun t => shared_lower t (choose t)) xs

theorem paired_attained (xs : List Pair) :
    ∃ choose : Pair → Setting, total shared xs = total (fun t => delta t (choose t)) xs :=
  ⟨fun t => least (delta t), rfl⟩

theorem common_attained (xs : List Pair) :
    ∃ s, common xs = fixed xs s ∧ ∀ v, common xs ≤ fixed xs v :=
  ⟨least (fixed xs), rfl, minimum (fixed xs)⟩

theorem order (xs : List Pair) :
    total separate xs ≤ total shared xs ∧ total shared xs ≤ common xs ∧
    common xs ≤ fixed xs nominal := by
  refine ⟨total_mono _ _ ?_ xs, paired_min xs (fun _ => least (fixed xs)), minimum (fixed xs) nominal⟩
  intro t
  exact separated_lower t (least (delta t)) (least (delta t))

theorem overstatement (xs : List Pair) :
    fixed xs nominal - total separate xs = total exposedF xs + total exposedA xs := by
  unfold fixed
  induction xs with
  | nil => simp [total]
  | cons t ts ih =>
    have h := adverse_identity t
    simp only [total]
    omega

theorem credit (xs : List Pair) (choose : Pair → Setting) (margin : Int)
    (h : margin < fixed xs nominal - (total exposedF xs + total exposedA xs)) :
    margin < total (fun t => delta t (choose t)) xs := by
  have a := overstatement xs
  have b := order xs
  have c := paired_min xs choose
  omega

#print axioms prefer_le
#print axioms minimum
#print axioms adverse_identity
#print axioms charges_nonnegative
#print axioms charge_pilot
#print axioms charge_baseline
#print axioms separated_lower
#print axioms shared_lower
#print axioms total_mono
#print axioms paired_min
#print axioms paired_attained
#print axioms common_attained
#print axioms order
#print axioms overstatement
#print axioms credit

def ensure (check : Bool) (why : String) : IO Unit := do
  if !check then throw <| IO.userError why

def numbers (s : String) : IO (List Int) := do
  let some xs := (s.splitOn " ").mapM String.toInt? | throw <| IO.userError "Expected numbers"
  return xs

def valid (s : Int) : Bool := [0,1,2,4,6].contains s
def bit (s : Int) : Int := if s = 1 then 1 else 0
def newHit (s : Int) : Bool := s % 8 % 4 ≥ 2 && s / 8 % 4 < 2
def newMissing (s : Int) : Bool := s % 8 ≥ 4 && s / 8 < 4

def select (a b c d e : Int) : Setting → Int
  | nominal => a
  | half => b
  | quarter => c
  | sliding => d
  | stiff => e

end RailEnvelope

open RailEnvelope
open RailEnvelope.Setting

def main (args : List String) : IO Unit := do
  let [path] := args | throw <| IO.userError "Expected ledger"
  let lines ← IO.FS.lines path
  ensure (lines.size == 38920) "Ledger length"
  let sizes : Array Nat := #[8192,4096,4096,8192,8192,2048,2048,2048]
  let mut pos := 0
  for idx in [:8] do
    let [group,n,base,one,localMin,each,u,w,x,y,r0,r1,r2,r3,r4] ← numbers lines[pos]!
      | throw <| IO.userError "Panel header"
    pos := pos+1
    ensure (group == Int.ofNat idx + 1 && n == Int.ofNat sizes[idx]!) "Panel order"
    let mut leastPair : Int := 0
    let mut leastPilot : Int := 0
    let mut fCost : Int := 0
    let mut aCost : Int := 0
    let mut impact : Int := 0
    let mut absent : Int := 0
    let mut sums : Array Int := #[0,0,0,0,0]
    for i in [:sizes[idx]!] do
      let [num,b0,b1,b2,b3,b4,p,k] ← numbers lines[pos]!
        | throw <| IO.userError "Pair fields"
      pos := pos+1
      ensure (num == Int.ofNat i+1) "Pair order"
      let outcomes := #[b0,b1,b2,b3,b4]
      for m in [:5] do
        let z := outcomes[m]!
        ensure (valid (z / 8) && valid (z % 8)) "Outcome code"
        sums := sums.set! m (sums[m]! + bit (z % 8) - bit (z / 8))
      if outcomes.any newHit then impact := impact + 1
      if outcomes.any newMissing then absent := absent + 1
      let code := select b0 b1 b2 b3 b4
      let t : Pair := ⟨fun s => bit (code s / 8), fun s => bit (code s % 8)⟩
      ensure (shared t == p) "Shared minimum"
      ensure (separate t == k) "Separate minimum"
      leastPair := leastPair + p
      leastPilot := leastPilot + k
      fCost := fCost + exposedF t
      aCost := aCost + exposedA t
    let f := select r0 r1 r2 r3 r4
    ensure (sums == #[r0,r1,r2,r3,r4] && r0 == base) "Setting totals"
    ensure (f (least f) == one) "Common floor"
    ensure (localMin == leastPair && each == leastPilot) "Lower totals"
    ensure (fCost == u && aCost == w && base-u-w == each) "Adverse totals"
    ensure (x == impact && y == absent) "Risk totals"
    ensure (each ≤ localMin && localMin ≤ one && one ≤ base) "Sensitivity order"
  ensure (pos == lines.size) "Trailing data"
  IO.println "Lean rail settings OK. 38912 pairs, 5 settings, 8 panels."
