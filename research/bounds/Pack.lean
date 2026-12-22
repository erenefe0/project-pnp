/- A truth assignment is the predicate selecting its true vertices.
   The graph CNF has one clause xᵤ ∨ xᵥ for each edge (u,v).
   A DNF with n terms is indexed by Fin n, including n = 0. -/
namespace ProjectPNP.GraphDNF

universe u
variable {V : Type u} {n : Nat}

def Covers (edge : V → V → Prop) (s : V → Prop) : Prop :=
  ∀ v w, edge v w → s v ∨ s w

def Included (s t : V → Prop) : Prop :=
  ∀ v, s v → t v

def MinimalCover (edge : V → V → Prop) (c : V → Prop) : Prop :=
  Covers edge c ∧ ∀ d, Covers edge d → Included d c → Included c d

structure Term (V : Type u) where
  positive : V → Prop
  negative : V → Prop

def Matches (t : Term V) (s : V → Prop) : Prop :=
  Included t.positive s ∧ ∀ v, t.negative v → ¬ s v

def Represents (edge : V → V → Prop) (dnf : Fin n → Term V) : Prop :=
  ∀ s, (∃ i, Matches (dnf i) s) ↔ Covers edge s

variable {edge : V → V → Prop} {dnf : Fin n → Term V}

/-- A term that matches a minimal cover has exactly that positive support.
    The match also ensures that the term contains no conflicting literals. -/
theorem matchingSupport (rep : Represents edge dnf) {c : V → Prop}
    (minimal : MinimalCover edge c) {i : Fin n} (hit : Matches (dnf i) c) :
    ∀ v, (dnf i).positive v ↔ c v := by
  have selfMatch : Matches (dnf i) (dnf i).positive :=
    ⟨fun _ h => h, fun v neg pos => hit.2 v neg (hit.1 v pos)⟩
  have cover := (rep (dnf i).positive).mp ⟨i, selfMatch⟩
  have reverse := minimal.2 (dnf i).positive cover hit.1
  exact fun v => ⟨hit.1 v, reverse v⟩

/-- Every inclusion-minimal cover occurs as the positive support of a term,
    even when the representation allows negative literals. -/
theorem minimalCoverOccurs (rep : Represents edge dnf) {c : V → Prop}
    (minimal : MinimalCover edge c) :
    ∃ i, Matches (dnf i) c ∧ ∀ v, (dnf i).positive v ↔ c v := by
  obtain ⟨i, hit⟩ := (rep c).mpr minimal.1
  exact ⟨i, hit, matchingSupport rep minimal hit⟩

/-- Two pointwise distinct minimal covers cannot use the same matching term. -/
theorem sameTermSameCover (rep : Represents edge dnf) {c d : V → Prop}
    (mc : MinimalCover edge c) (md : MinimalCover edge d) {i : Fin n}
    (hc : Matches (dnf i) c) (hd : Matches (dnf i) d) :
    ∀ v, c v ↔ d v := by
  intro v
  exact (matchingSupport rep mc hc v).symm.trans (matchingSupport rep md hd v)

def positiveDNF (family : Fin n → V → Prop) (i : Fin n) : Term V :=
  ⟨family i, fun _ => False⟩

/-- Given a minimal subcover for every cover, listing all minimal covers
    as positive terms suffices. Enumeration is pointwise, with repeats allowed. -/
theorem minimalCoversSuffice (family : Fin n → V → Prop)
    (subcover : ∀ s, Covers edge s → ∃ c, MinimalCover edge c ∧ Included c s)
    (sound : ∀ i, MinimalCover edge (family i))
    (complete : ∀ c, MinimalCover edge c → ∃ i, ∀ v, family i v ↔ c v) :
    Represents edge (positiveDNF family) := by
  intro s
  constructor
  · rintro ⟨i, hit⟩ v w e
    exact ((sound i).1 v w e).elim
      (fun h => Or.inl (hit.1 v h)) (fun h => Or.inr (hit.1 w h))
  · intro cover
    obtain ⟨c, minimal, inc⟩ := subcover s cover
    obtain ⟨i, eqv⟩ := complete c minimal
    exact ⟨i, fun v h => inc v ((eqv v).mp h), fun _ h => False.elim h⟩


private def first {k : Nat} : Fin (k+1) := ⟨0, Nat.succ_pos _⟩

private theorem splitIndex {k : Nat} (i : Fin (k+1)) :
    i = first ∨ ∃ j : Fin k, i = j.succ := by
  rcases i with ⟨_ | j, h⟩
  · exact Or.inl rfl
  · exact Or.inr ⟨⟨j, Nat.lt_of_succ_lt_succ h⟩, rfl⟩

private theorem afterFirst {k : Nat} (j : Fin k) : j.succ ≠ first := by
  intro eq
  have bad : j.val.succ = 0 := congrArg Fin.val eq
  cases bad

private def skipIndex {k : Nat} (a : Fin (k+1)) (j : Fin k) : Fin (k+1) :=
  if j.succ = a then first else j.succ

private theorem skipHits {k : Nat} {a x : Fin (k+1)} (ne : x ≠ a) :
    ∃ j : Fin k, skipIndex a j = x := by
  rcases splitIndex x with rfl | ⟨j, rfl⟩
  · rcases splitIndex a with rfl | ⟨j, rfl⟩
    · exact False.elim (ne rfl)
    · exact ⟨j, if_pos rfl⟩
  · exact ⟨j, if_neg ne⟩

/-- Finite pigeonhole for a total relation with disjoint fibers.
    Delete one witness at each step, without choosing a global function. -/
private theorem countHits {m : Nat} (R : Fin m → Fin n → Prop)
    (hit : ∀ i, ∃ j, R i j)
    (unique : ∀ i i' j, R i j → R i' j → i = i') : m ≤ n := by
  induction m generalizing n with
  | zero => exact Nat.zero_le _
  | succ m ih =>
    obtain ⟨a, ha⟩ := hit first
    cases n with
    | zero => exact Fin.elim0 a
    | succ n =>
      apply Nat.succ_le_succ
      apply ih (fun i j => R i.succ (skipIndex a j))
      · intro i
        obtain ⟨x, hx⟩ := hit i.succ
        have ne : x ≠ a := fun eq =>
          afterFirst i (unique _ _ a (eq ▸ hx) ha)
        obtain ⟨j, hj⟩ := skipHits ne
        exact ⟨j, hj.symm ▸ hx⟩
      · intro i i' j h h'
        exact Fin.succ_inj.mp (unique _ _ _ h h')

set_option maxHeartbeats 1500000
theorem pack [DecidableEq V] {k q : Nat} (rep : Represents edge dnf)
    (sym : ∀ v w, edge v w → edge w v) (simple : ∀ v, ¬ edge v v)
    (s l : Fin k → V) (c : Fin q → V)
    (inj : ∀ i j, s i = s j → i = j)
    (leaf : ∀ i v, edge (l i) v ↔ v = s i)
    (apart : ∀ i j, s i ≠ l j) (outside : ∀ i j, s i ≠ c j)
    (clique : ∀ i j, i ≠ j → edge (c i) (c j)) :
    k + q ≤ n := by
  let Z := fun (a : Fin (k+q)) (v : V) => (∃ i : Fin k, v = s i ∧ a.val < k ∧ a.val = i.val) ∨ (∃ i : Fin k, v = l i ∧ a.val < k ∧ a.val ≠ i.val) ∨ (∃ i : Fin k, v = l i ∧ k ≤ a.val) ∨ (∃ i : Fin q, v = c i ∧ k ≤ a.val ∧ a.val = k + i.val)
  let C := fun a v => ¬ Z a v
  have free : ∀ a v w, Z a v → Z a w → edge v w → False := by
    intro a v w hv hw e
    unfold Z at hv hw
    rcases hv with ⟨i,rfl,hi⟩ | ⟨i,rfl,hi⟩ | ⟨i,rfl,hi⟩ | ⟨i,rfl,hi⟩
    all_goals rcases hw with ⟨j,rfl,hj⟩ | ⟨j,rfl,hj⟩ | ⟨j,rfl,hj⟩ | ⟨j,rfl,hj⟩
    · have eq : i = j := by omega
      subst j
      exact simple (s i) e
    · have eq := inj _ _ ((leaf j _).mp (sym _ _ e)).symm
      omega
    · omega
    · omega
    · have eq := inj _ _ ((leaf i _).mp e).symm
      omega
    · exact apart i j ((leaf i _).mp e).symm
    · omega
    · omega
    · omega
    · omega
    · exact apart i j ((leaf i _).mp e).symm
    · exact outside i j ((leaf i _).mp e).symm
    · omega
    · omega
    · exact outside j i ((leaf j _).mp (sym _ _ e)).symm
    · have eq : i = j := by omega
      subst j
      exact simple (c i) e
  have cov : ∀ a, Covers edge (C a) := by
    intro a v w e
    by_cases h : Z a v
    · exact Or.inr (fun t => free a v w h t e)
    exact Or.inl h
  apply countHits (fun a j => Matches (dnf j) (C a))
  · exact fun a => (rep _).mpr (cov a)
  intro a b j ha hb
  have pos : Covers edge (dnf j).positive :=
    (rep _).mp ⟨j, fun _ h => h, fun v neg h => ha.2 v neg (ha.1 v h)⟩
  have no : ∀ v w, Z a v → Z b w → edge v w → False := by
    intro v w x y e
    exact (pos v w e).elim (fun t => ha.1 v t x) (fun t => hb.1 w t y)
  apply Fin.ext
  by_cases ne : a.val = b.val
  · exact ne
  exfalso
  by_cases x : a.val < k <;> by_cases y : b.val < k
  · let i : Fin k := ⟨a.val, by omega⟩
    let j : Fin k := ⟨b.val, by omega⟩
    exact no (s i) (l i) (Or.inl ⟨i, rfl, by constructor <;> dsimp [i,j] <;> omega⟩) (Or.inr (Or.inl ⟨i, rfl, by constructor <;> dsimp [i,j] <;> omega⟩)) (sym _ _ ((leaf i _).mpr rfl))
  · let i : Fin k := ⟨a.val, by omega⟩
    let j : Fin q := ⟨b.val-k, by omega⟩
    exact no (s i) (l i) (Or.inl ⟨i, rfl, by constructor <;> dsimp [i,j] <;> omega⟩) (Or.inr (Or.inr (Or.inl ⟨i, rfl, by omega⟩))) (sym _ _ ((leaf i _).mpr rfl))
  · let i : Fin q := ⟨a.val-k, by omega⟩
    let j : Fin k := ⟨b.val, by omega⟩
    exact no (l j) (s j) (Or.inr (Or.inr (Or.inl ⟨j, rfl, by omega⟩))) (Or.inl ⟨j, rfl, by constructor <;> dsimp [i,j] <;> omega⟩) ((leaf j _).mpr rfl)
  · let i : Fin q := ⟨a.val-k, by omega⟩
    let j : Fin q := ⟨b.val-k, by omega⟩
    exact no (c i) (c j) (Or.inr (Or.inr (Or.inr ⟨i, rfl, by constructor <;> dsimp [i,j] <;> omega⟩))) (Or.inr (Or.inr (Or.inr ⟨j, rfl, by constructor <;> dsimp [i,j] <;> omega⟩))) (clique i j (by intro h; have hh := congrArg Fin.val h; dsimp [i,j] at hh; omega))
#print axioms pack
end ProjectPNP.GraphDNF
