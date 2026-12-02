module

public import PQAggregation.FaultTolerance
public import Mathlib.Data.Fintype.Prod
public import Mathlib.Tactic.Linarith
public import Mathlib.Tactic.Positivity
public import Mathlib.Tactic.NormNum

/-!
# The baselines

Baseline 0, baseline 1 and the reference spec's carry-over of baseline 1 have one shape: every
unit of votes has its own `k` aggregators, and each of them proves that unit and no other
(`d = 1`). The unit is a subnet in the two baselines and a committee in the reference spec.

* `perSubnet S k`: the shape, for any number `S` of units and any `k`.
* `perSubnet_per_vote`: one vote is lost after `k` failures.
* `perSubnet_threshold`: with equal units, losing more than a share `q` of the votes takes
  `k·(⌊q·S⌋ + 1)` failures.
* `baseline1_threshold`, `baseline0_threshold`, `carryOver_threshold`: 24, 352 and 344 failures
  leave more than a third of one slot's votes without a proof.

As everywhere in this model, a failure is an aggregator that publishes nothing, the figures count
roles and not machines, and there is no fallback. Baseline 0 is taken at exactly 16 aggregators
on every subnet; today's lottery only targets that number.

Each instance is one slot. That losing more than a third of a slot's votes stops finality is the
prose's step and not a theorem here: it takes a budget per slot, alike slots and votes that stay
lost.
-/

set_option linter.unusedSectionVars false

@[expose] public section

namespace PQAggregation.Baselines

open Finset Assignment

/-- `S` units of votes with `k` aggregators each: aggregator `(s, i)` proves unit `s` only. -/
def perSubnet (S k : ℕ) : Assignment (Fin S) (Fin S × Fin k) := ⟨fun a => {a.1}⟩

variable (S k : ℕ)

theorem perSubnet_degree : (perSubnet S k).HasDegree 1 := fun _ => card_singleton _

theorem perSubnet_aggsOf (s : Fin S) :
    (perSubnet S k).aggsOf s = ({s} : Finset (Fin S)) ×ˢ (univ : Finset (Fin k)) := by
  ext ⟨t, i⟩
  rw [mem_aggsOf, mem_product]
  show s ∈ ({t} : Finset (Fin S)) ↔ t ∈ ({s} : Finset (Fin S)) ∧ i ∈ (univ : Finset (Fin k))
  rw [mem_singleton, mem_singleton]
  exact ⟨fun h => ⟨h.symm, mem_univ _⟩, fun h => h.1.symm⟩

theorem perSubnet_replication : (perSubnet S k).HasReplication k := by
  intro s
  rw [perSubnet_aggsOf, card_product, card_singleton, one_mul, card_univ, Fintype.card_fin]

/-- Aggregators that share a unit share all of them: the shape is a redundant assignment. -/
theorem perSubnet_redundant : (perSubnet S k).Redundant := by
  intro a b h
  obtain ⟨s, hs⟩ := h
  have h1 : s = a.1 := by simpa [perSubnet] using (mem_inter.1 hs).1
  have h2 : s = b.1 := by simpa [perSubnet] using (mem_inter.1 hs).2
  show ({a.1} : Finset (Fin S)) = {b.1}
  rw [← h1, ← h2]

/-- **One vote.** Losing a given unit takes exactly its `k` aggregators. -/
theorem perSubnet_per_vote (s : Fin S) :
    (perSubnet S k).tolerance (fun L => s ∈ L) = (k : WithTop ℕ) := by
  rw [tolerance_mem, perSubnet_replication S k s]

/-- Failing every aggregator of the units in `L` loses those units. -/
theorem subset_lost_product (L : Finset (Fin S)) :
    L ⊆ (perSubnet S k).lost (L ×ˢ (univ : Finset (Fin k))) := by
  intro s hs
  rw [mem_lost, perSubnet_aggsOf]
  exact product_subset_product (singleton_subset_iff.2 hs) subset_rfl

/-- **Losing `ℓ` units takes exactly `k·ℓ` failures**, for every `ℓ ≤ S`. The lower bound is
`floor_bound` with `d = 1`; the upper bound fails every aggregator of `ℓ` units. -/
theorem perSubnet_atLeast {ℓ : ℕ} (hℓ : ℓ ≤ S) :
    (perSubnet S k).tolerance (AtLeast ℓ) = ((k * ℓ : ℕ) : WithTop ℕ) := by
  apply le_antisymm
  · obtain ⟨L, -, hcard⟩ := exists_subset_card_eq (s := (univ : Finset (Fin S))) (n := ℓ)
      (by rw [card_univ, Fintype.card_fin]; exact hℓ)
    have hbad : AtLeast ℓ ((perSubnet S k).lost (L ×ˢ (univ : Finset (Fin k)))) :=
      hcard.symm.le.trans (card_le_card (subset_lost_product S k L))
    have h := tolerance_le hbad
    rwa [card_product, hcard, card_univ, Fintype.card_fin, mul_comm] at h
  · apply le_tolerance
    intro F hF
    have := floor_bound (fun a => (perSubnet_degree S k a).le) (perSubnet_replication S k) hF
    omega

/-- **Threshold tolerance of the shape.** With `n > 0` votes in every unit, losing more than a
share `q` of the votes takes `k·ℓ` failures, where `ℓ = ⌊q·S⌋ + 1` is the number of units that
hold more than that share, as long as there are that many units. -/
theorem perSubnet_threshold {n : ℕ} (hn : 0 < n) {q : ℚ} (hq : 0 ≤ q) {ℓ : ℕ}
    (hfloor : ⌊q * (S : ℚ)⌋₊ + 1 = ℓ) (hℓ : ℓ ≤ S) :
    (perSubnet S k).thresholdTolerance (fun _ => n) q = ((k * ℓ : ℕ) : WithTop ℕ) := by
  have key : ∀ L : Finset (Fin S), MoreThan (fun _ => n) q L ↔ AtLeast ℓ L := by
    intro L
    rw [moreThan_const_iff hn hq, Fintype.card_fin, hfloor]
  rw [← perSubnet_atLeast S k hℓ]
  apply le_antisymm
  · apply Finset.le_min
    intro m hm
    obtain ⟨F, hF, rfl⟩ := mem_image.1 hm
    exact tolerance_le ((key _).2 (mem_filter.1 hF).2)
  · apply Finset.le_min
    intro m hm
    obtain ⟨F, hF, rfl⟩ := mem_image.1 hm
    exact tolerance_le ((key _).1 (mem_filter.1 hF).2)

/-! ## The three instances -/

/-- Baseline 1, PQ Gasper: 16 subnets with 4 aggregators each. -/
abbrev baseline1 : Assignment (Fin 16) (Fin 16 × Fin 4) := perSubnet 16 4

/-- Baseline 0, today's BLS stack, at exactly 16 aggregators on each of its 64 subnets. -/
abbrev baseline0 : Assignment (Fin 64) (Fin 64 × Fin 16) := perSubnet 64 16

/-- The reference spec's carry-over of baseline 1: the 256 committees of a slot, with 4
aggregators each. -/
abbrev carryOver : Assignment (Fin 256) (Fin 256 × Fin 4) := perSubnet 256 4

/-- More than a third of `S` equal units is `ℓ` units. -/
theorem third_of {S ℓ : ℕ} (h1 : 3 * (ℓ - 1) ≤ S) (h2 : S < 3 * ℓ) (h0 : 1 ≤ ℓ) :
    ⌊(1 / 3 : ℚ) * (S : ℚ)⌋₊ + 1 = ℓ := by
  have h : ⌊(1 / 3 : ℚ) * (S : ℚ)⌋₊ = ℓ - 1 := by
    rw [Nat.floor_eq_iff (by positivity)]
    have e1 : ((3 * (ℓ - 1) : ℕ) : ℚ) ≤ (S : ℚ) := by exact_mod_cast h1
    have e2 : (S : ℚ) < ((3 * ℓ : ℕ) : ℚ) := by exact_mod_cast h2
    have e3 : ((ℓ - 1 : ℕ) : ℚ) + 1 = (ℓ : ℚ) := by
      rw [← Nat.cast_add_one, Nat.sub_add_cancel h0]
    push_cast at e1 e2
    constructor <;> linarith
  rw [h, Nat.sub_add_cancel h0]

/-- **Baseline 1: 4 for one vote.** -/
theorem baseline1_per_vote (s : Fin 16) : baseline1.tolerance (fun L => s ∈ L) = 4 :=
  perSubnet_per_vote 16 4 s

/-- **Baseline 1: 24 for more than a third of a slot's votes**, the aggregators of 6 of its 16
subnets. The prose reads it as the figure for finality. -/
theorem baseline1_threshold : baseline1.thresholdTolerance (fun _ => 1) (1 / 3) = 24 :=
  perSubnet_threshold 16 4 one_pos (by norm_num) (third_of (ℓ := 6) (by norm_num) (by norm_num)
    (by norm_num)) (by norm_num)

/-- **Baseline 0: 16 for one vote**, at exactly 16 aggregators per subnet. -/
theorem baseline0_per_vote (s : Fin 64) : baseline0.tolerance (fun L => s ∈ L) = 16 :=
  perSubnet_per_vote 64 16 s

/-- **Baseline 0: 352 for more than a third of a slot's votes**, the aggregators of 22 of its 64
subnets. -/
theorem baseline0_threshold : baseline0.thresholdTolerance (fun _ => 1) (1 / 3) = 352 :=
  perSubnet_threshold 64 16 one_pos (by norm_num) (third_of (ℓ := 22) (by norm_num) (by norm_num)
    (by norm_num)) (by norm_num)

/-- **The carry-over: 4 for one vote.** -/
theorem carryOver_per_vote (s : Fin 256) : carryOver.tolerance (fun L => s ∈ L) = 4 :=
  perSubnet_per_vote 256 4 s

/-- **The carry-over: 344 for more than a third of a slot's votes**, the aggregators of 86 of its
256 committees. -/
theorem carryOver_threshold : carryOver.thresholdTolerance (fun _ => 1) (1 / 3) = 344 :=
  perSubnet_threshold 256 4 one_pos (by norm_num) (third_of (ℓ := 86) (by norm_num) (by norm_num)
    (by norm_num)) (by norm_num)

end PQAggregation.Baselines
