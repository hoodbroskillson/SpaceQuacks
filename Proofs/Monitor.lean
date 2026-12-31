import Proofs.Contract

/- A second experiment. The C++ observer forms squared norms, dot product and
   sample count over 20 ticks of local flight. This module takes those sums as
   inputs. The replay checks both polarities against the recorded decisions.
   Norms and absolute inner product are in trillionths of a game unit squared. -/
namespace Storm.Guard

structure Window where
  n : Nat
  xx : Nat
  yy : Nat
  xy : Nat
  positive : Bool
  deriving Repr

def factor : Nat := 1000000000000

def good (n x y z : Nat) : Bool := decide (
  14 ≤ n ∧ n ≤ 20 ∧ factor*n ≤ 2500*x ∧ factor*n ≤ 2500*y ∧
  x ≤ 16*y ∧ y ≤ 16*x ∧ 0 < z ∧ x*y ≤ 4*z*z)

def allowed (s : Stamp) (ready : Bool) (w : Window) (flip : Bool) : Bool :=
  eligible s 1 0 && ready && good w.n w.xx w.yy w.xy && (w.positive != flip)

def certain (w : Window) : Bool := decide (
  14 ≤ w.n ∧ w.n ≤ 20 ∧ factor*w.n ≤ 2500*(w.xx-1) ∧ factor*w.n ≤ 2500*(w.yy-1) ∧
  w.xx+1 ≤ 16*(w.yy-1) ∧ w.yy+1 ≤ 16*(w.xx-1) ∧ 0 < w.xy-1 ∧
  (w.xx+1)*(w.yy+1) ≤ 4*(w.xy-1)*(w.xy-1))

def possible (w : Window) : Bool := decide (
  14 ≤ w.n ∧ w.n ≤ 20 ∧ factor*w.n ≤ 2500*(w.xx+1) ∧ factor*w.n ≤ 2500*(w.yy+1) ∧
  w.xx-1 ≤ 16*(w.yy+1) ∧ w.yy-1 ≤ 16*(w.xx+1) ∧
  (w.xx-1)*(w.yy-1) ≤ 4*(w.xy+1)*(w.xy+1))

def inside (w : Window) (x y z : Nat) : Prop :=
  w.xx-1 ≤ x ∧ x ≤ w.xx+1 ∧ w.yy-1 ≤ y ∧ y ≤ w.yy+1 ∧ w.xy-1 ≤ z ∧ z ≤ w.xy+1

theorem rounding_lower (w : Window) (x y z : Nat) (p : inside w x y z)
    (c : certain w = true) : good w.n x y z = true := by
  unfold inside at p
  simp only [certain, decide_eq_true_eq] at c
  simp only [good, decide_eq_true_eq]
  have a := Nat.mul_le_mul (show x ≤ w.xx+1 by omega) (show y ≤ w.yy+1 by omega)
  have b := Nat.mul_le_mul (show 4*(w.xy-1) ≤ 4*z by omega) (show w.xy-1 ≤ z by omega)
  omega

theorem rounding_upper (w : Window) (x y z : Nat) (p : inside w x y z)
    (ok : good w.n x y z = true) : possible w = true := by
  unfold inside at p
  simp only [good, decide_eq_true_eq] at ok
  simp only [possible, decide_eq_true_eq]
  have a := Nat.mul_le_mul (show w.xx-1 ≤ x by omega) (show w.yy-1 ≤ y by omega)
  have b := Nat.mul_le_mul (show 4*z ≤ 4*(w.xy+1) by omega) (show z ≤ w.xy+1 by omega)
  omega

theorem too_few (w : Window) (s : Stamp) (ready flip : Bool) (h : w.n < 14) :
    allowed s ready w flip = false := by
  simp [allowed,good,Nat.not_le_of_lt h]

theorem insufficient_time (w : Window) (s : Stamp) (flip : Bool) :
    allowed s false w flip = false := by simp [allowed]

theorem admission_required (w : Window) (s : Stamp) (ready flip : Bool)
    (h : allowed s ready w flip = true) : eligible s 1 0 = true ∧ ready = true := by
  simp only [allowed,Bool.and_eq_true] at h
  exact h.1.1

theorem never_both (s : Stamp) (w : Window) (ready : Bool) :
    (allowed s ready w false && allowed s ready w true) = false := by
  cases h : w.positive <;> simp [allowed,h]

theorem sign_reversal (s : Stamp) (w : Window) (ready : Bool)
    (h : allowed s ready w false = true) : allowed s ready w true = false := by
  have k := never_both s w ready
  simpa [h] using k

def active (s : Stamp) (w : Window) (reached flip : Bool) (tick : Nat) : Bool :=
  decide (20 ≤ tick) && allowed s reached w flip

variable {State Event Input Packet : Type}
theorem initial_local (s : Stamp) (w : Window) (ready flip : Bool) (tick : Nat)
    (loc : State → Input → State × Event)
    (aug : State → Input → Packet → State × Event)
    (st : State) (i : Input) (pkt : Option Packet) (h : tick < 20) :
    choose (active s w ready flip tick) loc aug st i pkt = loc st i := by
  simp [active,Nat.not_le_of_lt h,choose]

theorem rejected_history (s : Stamp) (w : Window) (ready flip : Bool)
    (loc : State → Input → State × Event)
    (aug : State → Input → Packet → State × Event)
    (supply : State → Input → Option Packet) (tick : State → Nat)
    (stop : State → Bool) (xs : List Input) (start : State)
    (closed : allowed s ready w flip = false) :
    history (fun state i => choose (active s w ready flip (tick state)) loc aug state i
      (supply state i)) stop start xs = history loc stop start xs := by
  apply same_history
  intro st i
  simp [active,closed,choose]

theorem recorded_advantage :
    (7750 : Int) - 7502 = 256 - 8 ∧ (7502 : Int) - 6884 = 625 - 7 ∧
    (7750 : Int) - 7771 = 2 - 23 ∧ 3991 + 1 ≤ (4362 : Nat) := by decide +kernel

#print axioms rounding_lower
#print axioms rounding_upper
#print axioms too_few
#print axioms insufficient_time
#print axioms admission_required
#print axioms never_both
#print axioms sign_reversal
#print axioms initial_local
#print axioms rejected_history
#print axioms recorded_advantage
end Storm.Guard
