"""Generate the finite archive certificate from the integer reference table."""
from audit import EXPECTED, IDS, GROUPS, HERE, summarize
import sys
out=HERE.parents[1]/'Proofs'/'Archive.lean'

def build():
    table=summarize()
    groups=[[i for i in IDS if lo<=i<=hi] for _,lo,hi in GROUPS]
    other=[i for i in IDS if not any(i in group for group in groups)]
    v=['''import Std
set_option maxHeartbeats 4000000
set_option maxRecDepth 8192
namespace Storm.Archive
-- Integer nano-newton metres. ±1 unit per input is a numerical guard
-- around this *recorded statistic*, not a physical uncertainty estimate.
structure Record where
  id : Nat
  sim : Int
  raw : Int
  corrected : Int
  deriving DecidableEq

structure Method where
  turbine : Nat
  firstMs : Nat
  lastExclusiveMs : Nat
  windowMs : Nat
  simHz : Nat
  labHz : Nat
  rotateFastYaw : Bool
  deriving DecidableEq

def recorded : Method := ⟨1,30000,60000,100,2500,250,true⟩
def cost (r : Record) (fixed : Bool) := if fixed then r.corrected else r.raw
def error (x y : Record) (f : Bool) := x.sim - y.sim - (cost x f - cost y f)
def safe (xs : List Record) (f : Bool) (b : Int) : Bool :=
  xs.all fun x => xs.all fun y => decide (error x y f + 4 ≤ b)

def accepts (proposed : Method) (xs : List Record) (f : Bool) (b : Int) : Bool :=
  decide (proposed = recorded) && safe xs f b

theorem other_config (m : Method) (xs : List Record) (f : Bool) (b : Int)
    (h : m ≠ recorded) : accepts m xs f b = false := by simp [accepts,h]

theorem recorded_bound {m : Method} {xs : List Record} {f : Bool} {b : Int}
    (valid : accepts m xs f b = true) {x y : Record} (hx : x ∈ xs) (hy : y ∈ xs)
    (sx sy tx ty : Int) (a : sx ≤ x.sim+1) (c : y.sim-1 ≤ sy)
    (d : cost x f-1 ≤ tx) (e : ty ≤ cost y f+1) :
    m = recorded ∧ sx-sy-(tx-ty) ≤ b := by
  simp only [accepts,safe,Bool.and_eq_true,decide_eq_true_eq,List.all_eq_true] at valid
  have bound := valid.2 x hx y hy
  unfold error at bound
  exact ⟨valid.1, by omega⟩

def explicitPair (xs : List Record) (m : Method) (f : Bool) (b : Int) (i j : Nat) : Bool :=
  accepts m xs f b && xs.any (fun x => x.id == i) && xs.any (fun y => y.id == j) && (i != j)
''']
    for key,row in EXPECTED.items():
        v.append(f'def r{key} : Record := ⟨{key},{row[0]},{row[1]},{row[2]}⟩')
    def names(ids):return '['+','.join('r'+str(i) for i in ids)+']'
    v.append('def excluded : List Record := '+names(other))
    checks=[]
    for g,group in enumerate(groups):
        v.append(f'def g{g} : List Record := '+names(group))
        for k,flag in [('raw','false'),('corrected','true')]:
            q=table[g][k]
            b=q['outward_nNm']
            name=f'bound_{g}_{k}';checks.append(name)
            v.append(f'''theorem {name} :
    accepts recorded g{g} {flag} {b} = true ∧
    error r{q["from_id"]} r{q["to_id"]} {flag} + 4 = {b} := by decide +kernel''')
    v.append('def sweeps := ['+','.join('g'+str(i) for i in range(8))+']')
    v.append('''theorem membership :
    (sweeps.flatten ++ excluded).length = 69 ∧
    ((sweeps.flatten ++ excluded).map Record.id).Nodup ∧
    sweeps.flatten.length = 60 ∧
    (sweeps.map fun s => s.length * (s.length-1)).sum = 452 := by decide +kernel
theorem cannot_mix :
    explicitPair g5 recorded true 88000000 991 988 = true ∧
    explicitPair g5 recorded true 88000000 991 1034 = false ∧
    explicitPair g5 recorded true 88000000 988 988 = false := by decide +kernel
theorem counterexample :
    r138.sim - r140.sim - 2 > 127000000 ∧
    r138.raw - r140.raw + 2 < 0 ∧
    r138.corrected - r140.corrected + 2 < 0 ∧
    error r1035 r1034 true - 4 > 87100000 ∧
    error r1035 r1034 false - 4 > 127000000 := by decide +kernel
end Storm.Archive''')
    checks+=['other_config','recorded_bound','membership','cannot_mix','counterexample']
    v.extend('#print axioms Storm.Archive.'+k for k in checks)
    return '\n'.join(v)+'\n'

if __name__=='__main__':
    body=build()
    if '--check' in sys.argv:
        if out.read_text(encoding='utf8')!=body:raise ValueError('Archive proof input mismatch')
    else:out.write_text(body,encoding='utf8')
