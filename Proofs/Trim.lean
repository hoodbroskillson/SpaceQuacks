import Std
set_option maxRecDepth 4096
set_option maxHeartbeats 3000000
set_option exponentiation.threshold 10000

/- The premises below are measured scalar summaries. The integer projection is
   checked against each binary64 comparison in tests/trim_lean.py. Nothing here
   certifies the contact dynamics, floating point solver or weather generator. -/
namespace Storm.Trim

def entry (reached offset speed vertical split tilt spin : Nat) : Bool :=
  decide (reached = 1 ∧ offset < 1300000 ∧ speed < 1800000 ∧ vertical < 3200000 ∧
    split < 420000 ∧ tilt < 70000 ∧ spin < 130000)

def paired (live a b : Nat) : Bool :=
  decide (live = 1 ∧ 0 < a ∧ 0 < b ∧ a ≤ 301 ∧ b ≤ 301 ∧ a ≤ b+200 ∧ b ≤ a+200)

def supported (both : Bool) (peak travel depth rebound swing load dwell hit escape : Nat) : Bool :=
  both && decide (peak ≤ 4000000 ∧ travel ≤ 1100000 ∧ depth ≤ 100000 ∧ rebound ≤ 1600000 ∧
    swing ≤ 1850000 ∧ 50000 < load ∧ 200 ≤ dwell ∧ hit = 0 ∧ escape = 0)

def finish (status gap : Nat) (entered retained : Bool) : Bool :=
  decide (status = 0 ∧ 0 < gap) && entered && retained

def encode (late early : Bool) : Nat := late.toNat + 2*early.toNat

theorem no_blocked_hold (s g : Nat) (a b : Bool) (h : s ≠ 0 ∨ g = 0) :
    finish s g a b = false := by
  have neg : ¬(s = 0 ∧ 0 < g) := by omega
  simp [finish,neg]

theorem same_boundary (r x y z d t w : Nat) (h : 420000 ≤ d) :
    entry r x y z d t w = false := by
  simp only [entry, decide_eq_false_iff_not]
  omega

theorem both_required (s g : Nat) (a b : Bool) (h : finish s g a b = true) :
    s = 0 ∧ 0 < g ∧ a = true ∧ b = true := by
  simp only [finish, Bool.and_eq_true, decide_eq_true_eq] at h
  exact ⟨h.1.1.1,h.1.1.2,h.1.2,h.2⟩

theorem threshold_miss (b : Bool) (p t d r w l n h e : Nat)
    (bad : l ≤ 50000 ∨ n < 200 ∨ h ≠ 0 ∨ e ≠ 0) :
    supported b p t d r w l n h e = false := by
  have neg : ¬(p ≤ 4000000 ∧ t ≤ 1100000 ∧ d ≤ 100000 ∧ r ≤ 1600000 ∧
        w ≤ 1850000 ∧ 50000 < l ∧ 200 ≤ n ∧ h = 0 ∧ e = 0) := by omega
  simp [supported,neg]

theorem decode_unambiguous (a b c d : Bool) (eq : encode a b = encode c d) :
    a = c ∧ b = d := by
  revert eq
  cases a <;> cases b <;> cases c <;> cases d <;> decide

theorem net_identity (both late early : Nat) :
    (both + early) + late = (both + late) + early := by omega

theorem observed_margin : 10000 * (7927-5840) > 2547*8192 ∧
    10000 * (7927-5840) < 2548*8192 := by decide

-- At p=1/200, the binomial mass at X<=1 equals
-- (199^8192 + 8192*199^8191)/200^8192. The tail budget is 0.05/210.
-- The second inequality is for zero added missing handoffs.
theorem contact_and_missing_limits :
    4200 * (199^8192 + 8192*199^8191) < 200^8192 ∧
    4200 * 199^8192 < 200^8192 := by decide +kernel

#print axioms no_blocked_hold
#print axioms same_boundary
#print axioms both_required
#print axioms threshold_miss
#print axioms decode_unambiguous
#print axioms net_identity
#print axioms observed_margin
#print axioms contact_and_missing_limits

def ensure (ok : Bool) (why : String) : IO Unit := do
  if !ok then throw <| IO.userError why

structure Result where
  held : Bool
  contact : Bool
  missing : Bool
  code : Nat

def score (id side : Nat) (s : String) : IO Result := do
  let some [i,j,status,gap,reached,live,x,y,z,split,tilt,spin,a,b,peak,travel,depth,rebound,
            swing,load,dwell,hit,escape,entered,engaged,retained,rail,code] :=
            (s.splitOn " ").mapM String.toNat? | throw <| IO.userError "Invalid trim row"
  ensure (i == id && j == side) "Trim pair ordering"
  ensure (status ≤ 3 && reached ≤ 1 && live ≤ reached && hit ≤ 1 && escape ≤ 1 &&
          (status == 0) == (gap > 0) && (status == 3) == (reached == 0)) "Trim path flag"
  let ok := entry reached x y z split tilt spin
  ensure (ok.toNat == entered) "Trim entry mismatch"
  let together := paired live a b
  ensure (together.toNat == engaged) "Trim timing mismatch"
  let support := supported together peak travel depth rebound swing load dwell hit escape
  ensure (support.toNat == retained) "Trim support mismatch"
  ensure ((ok && support).toNat == rail) "Trim rail mismatch"
  return ⟨finish status gap ok support, status == 1 || status == 2 || hit == 1, reached == 0, code⟩
end Storm.Trim

open Storm.Trim
def main (args : List String) : IO Unit := do
  let [path] := args | throw <| IO.userError "Expected trim file"
  let rows ← IO.FS.lines path
  ensure (rows.size == 16384) "Incomplete trim sample"
  let mut totals := #[0,0,0,0]
  let mut late := 0
  let mut early := 0
  let mut added := 0
  let mut missing := 0
  for i in [:8192] do
    let a ← score (i+1) 0 rows[2*i]!
    let b ← score (i+1) 1 rows[2*i+1]!
    let k := encode a.held b.held
    ensure (k == a.code && k == b.code) "Trim outcome mismatch"
    totals := totals.modify k (· + 1)
    late := late + a.held.toNat
    early := early + b.held.toNat
    if b.contact && !a.contact then added := added + 1
    if b.missing && !a.missing then missing := missing + 1
  ensure (totals == #[213,52,2139,5788] && late == 5840 && early == 7927 &&
          early + totals[1]! == late + totals[2]!) "Trim paired counts"
  ensure (added == 1 && missing == 0) "Trim risk counts"
  IO.println "Lean trim replay OK. 8192 pairs, 5840 late, 7927 early, 2139 gained, 52 lost, 1 added interference, 0 added missing."
