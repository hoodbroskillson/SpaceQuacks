import Std
/- 
The two strata are normal hard weather and an immediate turn at the
5 m crossing. Every variable is an integer numerator with a common
denominator. The assumptions about how histories are sampled and the
input confidence statements are outside this model.
-/
namespace Storm.Blend

def weighted (m d a b : Int) : Int := (d-m)*a+m*b

theorem order_preserved (m d la lb a b : Int)
    (hm : 0 ≤ m) (hd : m ≤ d) (h : la ≤ a) (j : lb ≤ b) :
    weighted m d la lb ≤ weighted m d a b := by
  have f := Int.mul_le_mul_of_nonneg_left h (show 0 ≤ d-m by omega)
  have g := Int.mul_le_mul_of_nonneg_left j hm
  unfold weighted
  omega

theorem constant (m d a : Int) : weighted m d a a = d*a := by
  unfold weighted
  rw [Int.sub_mul]
  omega

theorem bounded_risk (m d x y cap : Int)
    (hm : 0 ≤ m) (hd : m ≤ d) (hx : x ≤ cap) (hy : y ≤ cap) :
    weighted m d x y ≤ d*cap := by
  have h := order_preserved m d x y cap cap hm hd hx hy
  rwa [constant] at h

theorem simultaneous (m d lo0 lo1 a b hi0 hi1 : Int)
    (hm : 0 ≤ m) (hd : m ≤ d)
    (l0 : lo0 ≤ a) (l1 : lo1 ≤ b) (h0 : a ≤ hi0) (h1 : b ≤ hi1) :
    weighted m d lo0 lo1 ≤ weighted m d a b ∧
    weighted m d a b ≤ weighted m d hi0 hi1 :=
  ⟨order_preserved m d lo0 lo1 a b hm hd l0 l1, order_preserved m d a b hi0 hi1 hm hd h0 h1⟩

theorem rearrange (m d a b : Int) :
    weighted m d a b = d*a+m*(b-a) := by
  unfold weighted
  rw [Int.sub_mul, Int.mul_sub]
  omega

theorem increasing (m n d a b : Int) (hab : a ≤ b) (hm : m ≤ n) :
    weighted m d a b ≤ weighted n d a b := by
  rw [rearrange, rearrange]
  have h := Int.mul_le_mul_of_nonneg_right hm (show 0 ≤ b-a by omega)
  omega

theorem first_step (m n d a b cap : Int) (hab : a ≤ b)
    (prev : weighted (m-1) d a b ≤ d*cap)
    (next : d*cap < weighted m d a b) :
    (d*cap < weighted n d a b ↔ m ≤ n) := by
  constructor
  · intro h
    by_cases g : m ≤ n
    · exact g
    · have l := increasing n (m-1) d a b hab (by omega)
      omega
  · intro h
    have l := increasing m n d a b hab h
    omega

theorem strict_decision (m d a b la lb cap : Int) (hm : 0 ≤ m) (hd : m ≤ d)
    (h : la ≤ a) (j : lb ≤ b) (test : d*cap < weighted m d la lb) :
    d*cap < weighted m d a b := by
  have h1 := order_preserved m d la lb a b hm hd h j
  omega

#print axioms order_preserved
#print axioms constant
#print axioms bounded_risk
#print axioms simultaneous
#print axioms rearrange
#print axioms increasing
#print axioms first_step
#print axioms strict_decision

def ensure (ok : Bool) (why : String) : IO Unit := do
  if !ok then throw <| IO.userError why

def row (s : String) : IO (List Int) := do
  let some ns := (s.splitOn " ").mapM String.toInt? | throw <| IO.userError "Invalid mixture row"
  return ns
end Storm.Blend

open Storm.Blend

def main (args : List String) : IO Unit := do
  let [path] := args | throw <| IO.userError "Expected mixture input"
  let lines ← IO.FS.lines path
  ensure (lines.size == 104) "Mixture length"
  let [n, base, scale, margin, expected] ← row lines[0]! | throw <| IO.userError "Mixture specification"
  ensure (n == 65536 && base == 4320 && scale == 100000000 && margin == 500000) "Mixture parameters"
  let [lo,hi,x,y] ← row lines[1]! | throw <| IO.userError "Missing normal row"
  let [flo,fhi,fx,fy] ← row lines[2]! | throw <| IO.userError "Missing reversed row"
  for v in #[lo,hi,flo,fhi] do
    ensure (-scale ≤ v && v ≤ scale) "Invalid mixture range"
  for v in #[x,y,fx,fy] do
    ensure (0 ≤ v && v ≤ scale) "Invalid mixture risk"
  ensure (lo ≤ hi && flo ≤ fhi) "Mixture intervals"
  let mut first : Int := 101
  for i in [:101] do
    let [p,a,b,c,e,ok] ← row lines[i+3]! | throw <| IO.userError "Invalid mixture data"
    ensure (p == Int.ofNat i) "Mixture order"
    ensure (a == weighted p 100 lo flo && b == weighted p 100 hi fhi) "Mixture net"
    ensure (c == weighted p 100 x fx && e == weighted p 100 y fy) "Mixture risk"
    let test := decide (100*margin < a ∧ c ≤ 100*margin ∧ e ≤ 100*margin)
    ensure (ok == (if test then 1 else 0)) "Mixture decision"
    if test && first == 101 then first := p
  ensure (first == expected) "Mixture threshold"
  IO.println s!"Lean mixture OK. 101 choices. First whole percent {first} (101 means none)."
