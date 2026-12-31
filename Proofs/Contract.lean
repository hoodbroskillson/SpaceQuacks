import Proofs.Trust
namespace Storm

structure Cert where
  calN : Nat
  radius : Nat
  n : Nat
  inside : Nat
  rescue : Nat
  spoil : Nat
  outSpoil : Nat
  strike : Nat
  abort : Nat
  rescueL : Nat
  spoilU : Nat
  outsideU : Nat
  alpha : Nat
  strikeU : Nat
  abortU : Nat
  deriving DecidableEq, Repr

def scale : Nat := 1000000
def c1 : Cert :=
  ⟨4300,3457,12899,12533,417,16,2,0,5,28994,2446,27016,32672,457,1164⟩
def c2 : Cert :=
  ⟨1764,4716,5295,5181,144,10,1,0,4,21864,4323,68830,27670,1112,2531⟩
def c3 : Cert :=
  ⟨0,0,0,0,0,0,0,0,0,0,scale,scale,scale,scale,scale⟩
def rank (n : Nat) := ((n+1)*975+999)/1000

def award (c : Cert) : Bool :=
  decide (256 ≤ c.calN ∧ rank c.calN ≤ c.calN ∧ c.radius ≤ 4500 ∧
    1024 ≤ c.n ∧ c.alpha ≤ 50000 ∧ c.spoilU < c.rescueL ∧ c.abortU ≤ 5000) &&
  clear scale c.alpha (c.rescueL-c.spoilU) c.outsideU 0 5000 c.strikeU 5000

theorem finite_gate :
    award c1 = true ∧ award c2 = false ∧ award c3 = false ∧
    rank c1.calN = 4194 ∧ rank c2.calN = 1721 ∧ rank c3.calN = 1 := by decide +kernel

theorem margin_one :
    (scale-c1.alpha)*(c1.rescueL-c1.spoilU) > c1.alpha*c1.outsideU + scale*24797 :=
  by decide +kernel

theorem no_sparse (c : Cert) (h : c.calN < 256 ∨ c.n < 1024 ∨ c.calN < rank c.calN) :
    award c = false := by
  have k : ¬ (256 ≤ c.calN ∧ rank c.calN ≤ c.calN ∧ c.radius ≤ 4500 ∧
    1024 ≤ c.n ∧ c.alpha ≤ 50000 ∧ c.spoilU < c.rescueL ∧ c.abortU ≤ 5000) := by omega
  simp only [award, decide_eq_false k, Bool.false_and]

-- Applying the numerical bounds clears the game's strict margin. The confidence
-- events and the coverage of the operating population are explicit hypotheses.
theorem conditional (miss good bad : Int) (h0 : 0 ≤ miss) (hm : miss ≤ 32672)
    (hg : 26548 ≤ good) (hb : -27016 ≤ bad) :
    (1000000-miss)*good + miss*bad > 1000000*24797 := by
  have bound := trust_gain 1000000 miss 32672 good bad 26548 27016 0 24797
    h0 hm (by decide) hg hb (by decide) (by decide)
  simpa using bound

def manifest (ks : List Nat) (n : Nat) : Bool := decide (ks = List.range n)
theorem complete (ks : List Nat) (n : Nat) (h : manifest ks n = true) :
    ks.length = n ∧ ks.Nodup ∧ (∀ k, k ∈ ks ↔ k < n) := by
  simp only [manifest,decide_eq_true_eq] at h
  subst ks
  simp [List.nodup_range]

def credited (armA armF keyA keyF : Nat) : Bool :=
  decide (armA = 1 ∧ armF = 6 ∧ keyA = keyF)
theorem matched (a f i j : Nat) (h : credited a f i j = true) :
    a = 1 ∧ f = 6 ∧ i = j := by simpa only [credited,decide_eq_true_eq] using h

-- Two-fitting secondary endpoint, in integer micro-units with strict limits.
def arrival (left right horizontal vertical split tilt spin : Nat) (strike : Bool) : Bool :=
  decide (max left right < 1300000 ∧ horizontal < 1800000 ∧ vertical < 3200000 ∧
    split < 420000 ∧ tilt < 70000 ∧ spin < 130000 ∧ strike = false)
theorem both_fittings (l r h v d a w : Nat) (contact : Bool)
    (ok : arrival l r h v d a w contact = true) :
    l < 1300000 ∧ r < 1300000 ∧ h < 1800000 ∧ v < 3200000 ∧ d < 420000 ∧
    a < 70000 ∧ w < 130000 ∧ contact = false := by
  simp only [arrival,decide_eq_true_eq] at ok
  exact ⟨by omega, by omega, ok.2⟩

-- Compare two full advantages. If the transfer penalty is at most B and
-- the lower gain clears margin + B, then the target clears the margin.
theorem bridge (lo sim refAdv correction margin : Int)
    (lower : lo ≤ sim) (valid : sim - refAdv ≤ correction)
    (pass : margin + correction < lo) : margin < refAdv := by omega

theorem holdout_count :
    (11597 : Int) - 11134 = 475 - 12 ∧
    (23885 : Int) - 23422 = 475 - 12 ∧
    11122 + 475 + 12 + 679 = (12288 : Nat) := by decide +kernel

end Storm
#print axioms Storm.finite_gate
#print axioms Storm.margin_one
#print axioms Storm.no_sparse
#print axioms Storm.conditional
#print axioms Storm.complete
#print axioms Storm.matched
#print axioms Storm.both_fittings
#print axioms Storm.bridge
#print axioms Storm.holdout_count
