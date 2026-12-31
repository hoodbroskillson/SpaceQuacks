import Std
set_option maxRecDepth 8192
set_option maxHeartbeats 3000000
set_option exponentiation.threshold 5000
namespace Storm
-- After n zero reversals a one-sided 97.5% upper confidence limit is
-- q = 1 - (1/40)^(1/n). At allowance 3/d the strict comparison is
-- 40 (d-3)^n < d^n. The two inequalities check both adjacent integers.
def brackets (d n : Nat) : Prop :=
  3 < d ∧ 0 < n ∧ 40 * (d-3)^n < d^n ∧ d^(n-1) ≤ 40 * (d-3)^(n-1)

instance (d n : Nat) : Decidable (brackets d n) := by unfold brackets; infer_instance

theorem direct_1000 : brackets 1008 1238 := by decide +kernel
theorem cost_1000 : brackets 2000 2458 := by decide +kernel
theorem direct_100 : brackets 108 131 := by decide +kernel
theorem cost_100 : brackets 200 245 := by decide +kernel
theorem direct_50 : brackets 58 70 := by decide +kernel
theorem cost_50 : brackets 100 122 := by decide +kernel
theorem direct_40 : brackets 48 58 := by decide +kernel
theorem cost_40 : brackets 80 97 := by decide +kernel
theorem direct_25 : brackets 33 39 := by decide +kernel
theorem cost_25 : brackets 50 60 := by decide +kernel

theorem reduced_1238 : 40 * 335^1238 < 336^1238 ∧
    336^1237 ≤ 40 * 335^1237 := by decide +kernel

-- 69 clean hypothetical checks give 0.052058 < q < 0.052059.
theorem q69 : 40 * (1000000-52059)^69 < 1000000^69 ∧
              1000000^69 < 40*(1000000-52058)^69 := by decide +kernel

end Storm
#print axioms Storm.direct_1000
#print axioms Storm.cost_1000
#print axioms Storm.direct_100
#print axioms Storm.cost_100
#print axioms Storm.direct_50
#print axioms Storm.cost_50
#print axioms Storm.direct_40
#print axioms Storm.cost_40
#print axioms Storm.direct_25
#print axioms Storm.cost_25
#print axioms Storm.reduced_1238
#print axioms Storm.q69
