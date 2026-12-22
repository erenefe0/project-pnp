import Lean.Elab.Tactic.SolveByElim
/- Protocol leaves for a finite relation. A trace lists cell allocations
   in reverse order. Repeated cells allow a second pass. -/
namespace Dual
variable {C E : Type}
abbrev Region (C : Type) := C → Bool
abbrev Trace (C : Type) := List (C × Nat)

def mass (r : Region C) : Trace C → Nat
  | [] => 0
  | (x,d)::xs => (if r x then d else 0) + mass r xs

def left (r q : Region C) : Region C := fun x => r x && q x
def right (r q : Region C) : Region C := fun x => r x && !q x

variable {ok : E → Region C} {asks : Region C → Region C → Prop}
variable {r q : Region C} {k m n : Nat} {xs : Trace C}

-- The legal increments are exactly those that fit every touched label.
inductive Legal (ok : E → Region C) (k : Nat) : Trace C → Prop
  | nil : Legal ok k []
  | step {x d xs} : Legal ok k xs →
      (∀ e, ok e x = true → mass (ok e) xs + d ≤ k) →
      Legal ok k ((x,d)::xs)

theorem capacity (h : Legal ok k xs) (e : E) : mass (ok e) xs ≤ k := by
  induction h with
  | nil => exact Nat.zero_le _
  | @step x d xs _ fits ih =>
    by_cases a : ok e x = true
    · rw [mass, if_pos a, Nat.add_comm]
      solve_by_elim (maxDepth := 10) [fits]
    rw [mass, if_neg a, Nat.zero_add]
    exact ih

theorem mono (a b : Region C) (sub : ∀ x, a x = true → b x = true) (w : Trace C) :
    mass a w ≤ mass b w := by
  induction w with
  | nil => exact Nat.le_refl _
  | cons t ts ih =>
    obtain ⟨x,d⟩ := t
    rw [mass,mass]
    apply Nat.add_le_add _ ih
    by_cases h : a x = true
    · rw [if_pos h,if_pos (sub x h)]
      exact Nat.le_refl _
    rw [if_neg h]
    exact Nat.zero_le _

theorem partition (r q : Region C) (w : Trace C) :
    mass r w = mass (left r q) w + mass (right r q) w := by
  induction w with
  | nil => rfl
  | cons t ts ih =>
    obtain ⟨x,d⟩ := t
    rw [mass,mass,mass,ih,Nat.add_add_add_comm]
    congr 1
    unfold left right
    cases h : r x <;> cases g : q x <;> first | rfl | exact (Nat.zero_add _).symm

-- asks can restrict a test to a proper row or column split.
inductive Protocol (ok : E → Region C) (asks : Region C → Region C → Prop) :
    Region C → Nat → Prop
  | leaf {r} (e : E) (h : ∀ x, r x = true → ok e x = true) : Protocol ok asks r 1
  | fork {r q m n} (test : asks r q) :
      Protocol ok asks (left r q) m → Protocol ok asks (right r q) n →
      Protocol ok asks r (m+n)

theorem weighted (p : Protocol ok asks r n) (h : Legal ok k xs) :
    mass r xs ≤ n*k := by
  induction p with
  | @leaf r e sub =>
    rw [Nat.one_mul]
    exact Nat.le_trans (mono r (ok e) sub xs) (capacity h e)
  | @fork r q m n _ _ _ a b =>
    rw [partition r q,Nat.add_mul]
    solve_by_elim (maxDepth := 10) [Nat.add_le_add]

def bound (r : Region C) (k : Nat) (w : Trace C) := (mass r w + k - 1) / k

theorem rounded (p : Protocol ok asks r n) (h : Legal ok k xs) (pos : 0 < k) :
    bound r k xs ≤ n := by
  apply (Nat.div_le_iff_le_mul pos).mpr
  solve_by_elim (maxDepth := 10) [Nat.sub_le_sub_right, Nat.add_le_add_right, weighted]

-- For each possible first test the two sides may use different traces.
theorem firstSplit (p : Protocol ok asks r n) (pos : 0 < k)
    (noLeaf : ∀ e, ¬ (∀ x, r x = true → ok e x = true))
    (cert : ∀ q, asks r q → ∃ u v, Legal ok k u ∧ Legal ok k v ∧
      m ≤ bound (left r q) k u + bound (right r q) k v) : m ≤ n := by
  cases p with
  | leaf e sub => exact False.elim (noLeaf e sub)
  | fork test a b =>
    obtain ⟨u,v,hu,hv,le⟩ := cert _ test
    apply Nat.le_trans le; solve_by_elim (maxDepth := 10) [Nat.add_le_add, rounded, Nat.le_trans]

#print axioms capacity
#print axioms weighted
#print axioms rounded
#print axioms firstSplit
end Dual
