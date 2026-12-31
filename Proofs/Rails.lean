import Std

/- Most recent observation first. The software loads integers in millionths.
   The archive producer separately compares every rounded predicate with its
   binary64 source. No theorem here assumes a real rocket behaves this way. -/
namespace Storm.Rails

def runLength : List Bool → Nat
  | [] => 0
  | true :: tail => 1 + runLength tail
  | false :: _ => 0

theorem support_suffix (n : Nat) (xs : List Bool) :
    n ≤ runLength xs ↔ n ≤ xs.length ∧ ∀ b ∈ xs.take n, b = true := by
  induction n generalizing xs with
  | zero => simp
  | succ n ih =>
    cases xs with
    | nil => simp [runLength]
    | cons b tail =>
      cases b
      · simp [runLength]
      · simp [runLength, Nat.add_comm 1, ih]

def step (ok : Bool) (n : Nat) : Nat := if ok then n+1 else 0

theorem update_run (b : Bool) (xs : List Bool) :
    step b (runLength xs) = runLength (b :: xs) := by
  cases b <;> simp [step,runLength,Nat.add_comm]

def both (a b : Nat) : Bool := decide (50000 < a ∧ 50000 < b)

theorem strict_weight_cutoff (a b : Nat) (h : a ≤ 50000 ∨ b ≤ 50000) :
    both a b = false := by simp only [both, decide_eq_false_iff_not]; omega

def engage (previous tick : Nat) (load : Nat) : Nat :=
  if previous == 0 && load > 50000 then tick+1 else previous

theorem remember_first (previous tick load : Nat) (h : 0 < previous) :
    engage previous tick load = previous := by
  simp [engage, Nat.ne_of_gt h]

theorem mark_first (tick load : Nat) (h : 50000 < load) :
    engage 0 tick load = tick+1 := by simp [engage,h]

-- First engagement is numbered from one, so zero means never engaged.
def paired (stride left right : Nat) : Bool := decide (
    0 < left ∧ 0 < right ∧ left ≤ 75*stride+1 ∧ right ≤ 75*stride+1 ∧
    left ≤ right+50*stride ∧ right ≤ left+50*stride)

theorem late_side (stride left right : Nat)
    (h : 75*stride+1 < left ∨ 75*stride+1 < right) :
    paired stride left right = false := by
  simp only [paired,decide_eq_false_iff_not]; omega

theorem asymmetric_gap (stride left right : Nat)
    (h : left > right+50*stride ∨ right > left+50*stride) :
    paired stride left right = false := by
  simp only [paired,decide_eq_false_iff_not]; omega

theorem symmetric (s a b : Nat) : paired s a b = paired s b a := by
  apply Bool.eq_iff_iff.mpr
  simp only [paired, decide_eq_true_eq]
  omega

def fits (offset speed vertical split tilt spin : Nat) : Bool := decide (
    offset < 1300000 ∧ speed < 1800000 ∧ vertical < 3200000 ∧
    split < 420000 ∧ tilt < 70000 ∧ spin < 130000)

def within (peak travel depth rebound swing flags : Nat) : Bool := decide (
    peak ≤ 4000000 ∧ travel ≤ 1100000 ∧ depth ≤ 100000 ∧
    rebound ≤ 1600000 ∧ swing ≤ 1850000 ∧ flags = 0)

theorem unsafe_tick (p t d r s flags : Nat) (h : flags ≠ 0) :
    within p t d r s flags = false := by simp [within,h]

def retained (stride left right dwell : Nat) (clean : Bool) : Bool :=
  clean && paired stride left right && decide (50*stride ≤ dwell)

def held (stride left right dwell : Nat) (entry clean : Bool) : Bool :=
  entry && retained stride left right dwell clean

theorem hold_implies_last_half_second (s a b : Nat) (x : List Bool) (e c : Bool)
    (h : held s a b (runLength x) e c = true) :
    50*s ≤ x.length ∧ ∀ v ∈ x.take (50*s), v = true := by
  simp only [held,retained,Bool.and_eq_true,decide_eq_true_eq] at h
  exact (support_suffix _ _).mp h.2.2

theorem active_collision_fails (s a b t : Nat) (e : Bool) :
    held s a b t e false = false := by simp [held,retained]

theorem insufficient_entry (s a b t : Nat) (c : Bool) :
    held s a b t false c = false := by simp [held]

theorem nominal_unchecked :
    paired 4 570 14 = false ∧ held 4 570 14 151 true true = false := by decide

theorem nominal_checked :
    paired 4 122 17 = true ∧ held 4 122 17 599 true true = true := by decide

theorem dwell_boundary : held 4 122 17 199 true true = false ∧
    held 4 122 17 200 true true = true := by decide

#print axioms support_suffix
#print axioms update_run
#print axioms strict_weight_cutoff
#print axioms remember_first
#print axioms mark_first
#print axioms late_side
#print axioms asymmetric_gap
#print axioms symmetric
#print axioms unsafe_tick
#print axioms hold_implies_last_half_second
#print axioms active_collision_fails
#print axioms insufficient_entry
#print axioms nominal_unchecked
#print axioms nominal_checked
#print axioms dwell_boundary
end Storm.Rails

open Storm.Rails

def ensure (b : Bool) (msg : String) : IO Unit := do
  if !b then throw <| IO.userError msg

def readLineN (s : String) : IO (List Nat) := do
  match (s.splitOn " ").mapM String.toNat? with
  | none => throw <| IO.userError "Numeric rail input required"
  | some row => return row

def main (args : List String) : IO Unit := do
  let trim := args.length == 2 && args[1]? == some "trim"
  let reflex := args.length == 2 && args[1]? == some "reflex"
  let some path := args.head? | throw <| IO.userError "Expected support file"
  ensure (trim || reflex || args.length == 1) "Unknown rail mode"
  let rows ← IO.FS.lines path
  let cases := if trim then 2 else 4
  ensure (rows.size == cases * 6485) "Incomplete support traces"
  let mut pos := 0
  for trial in [:cases] do
    for mode in [:5] do
      let [caseNo,v,x,y,z,gap,tilt,spin,first,second,elapsed,entry,engaged,hold,hit] ←
        readLineN rows[pos]! | throw <| IO.userError "Bad run header"
      ensure (caseNo == trial && v == mode) "Run order changed"
      let stride := if mode == 1 then 8 else if mode == 2 then 16 else 4
      let ok := fits x y z gap tilt spin
      ensure (ok.toNat == entry) "Entry mismatch"
      pos := pos + 1
      let mut left := 0
      let mut right := 0
      let mut dwell := 0
      let mut clean := true
      let mut supported := []
      for tick in [:180*stride] do
        let [t,a,b,p,travel,d,r,s,h] ← readLineN rows[pos]! |
          throw <| IO.userError "Bad sample layout"
        ensure (t == tick) "Sample order changed"
        pos := pos+1
        left := engage left t a
        right := engage right t b
        clean := clean && within p travel d r s h
        dwell := step (both a b) dwell
        supported := both a b :: supported
      ensure (left == first && right == second) "First load mismatch"
      ensure (dwell == elapsed && dwell == runLength supported) "Final dwell mismatch"
      ensure ((paired stride left right).toNat == engaged) "Pairing mismatch"
      ensure ((retained stride left right dwell clean).toNat == hold) "Support mismatch"
      let score := held stride left right dwell ok clean
      let target := if trim then trial == 1 else if reflex then trial < 2 || (trial == 3 && mode < 4) else trial != 2
      ensure (score.toNat == hit && score == target) "Film verdict changed"
  ensure (pos == rows.size) "Unconsumed rows"
  if trim then IO.println "Lean trim film OK. 12960 ticks, 10 runs, 5 holds, 5 misses."
  else if reflex then IO.println "Lean Reflex film OK. 25920 ticks, 20 runs, 14 holds, 6 misses."
  else IO.println "Lean support replay OK. 25920 ticks, 20 runs, 15 holds, 5 misses."
