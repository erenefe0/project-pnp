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

#print axioms matchingSupport
#print axioms minimalCoverOccurs
#print axioms sameTermSameCover
#print axioms minimalCoversSuffice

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

variable {k : Nat}

/-- A leaf for each of k distinct support vertices forces at least k+1 DNF
    terms. Supports and leaves are disjoint. These local hypotheses do not
    require that the list of supports is exhaustive. -/
theorem supportLowerBound [DecidableEq V] (rep : Represents edge dnf)
    (sym : ∀ v w, edge v w → edge w v) (simple : ∀ v, ¬ edge v v)
    (support leaf : Fin k → V)
    (distinct : ∀ i j, support i = support j → i = j)
    (disjoint : ∀ i j, support i ≠ leaf j)
    (adj : ∀ i, edge (leaf i) (support i))
    (only : ∀ i v, edge (leaf i) v → v = support i) : k+1 ≤ n := by
  -- The first assignment omits all chosen leaves. Assignment i.succ
  -- exchanges leaf i for its support in the omitted set.
  let C := fun (a : Fin (k+1)) (v : V) =>
    (∀ i, v = leaf i → a = i.succ) ∧ (∀ i, v = support i → a ≠ i.succ)
  have covers : ∀ a, Covers edge (C a) := by
    intro a v w e
    cases Decidable.em (C a v) with
    | inl hv => exact Or.inl hv
    | inr hv =>
      right
      constructor
      · intro i he
        have ve := only i v (he ▸ sym v w e)
        apply Decidable.byContradiction
        intro ne
        apply hv
        constructor
        · intro j h
          exact False.elim (disjoint i j (ve.symm.trans h))
        · intro j h
          have eq := distinct i j (ve.symm.trans h)
          exact eq ▸ ne
      · intro i he ae
        apply hv
        constructor
        · intro j h
          have eq := distinct i j (he.symm.trans (only j w (h ▸ e)))
          exact eq ▸ ae
        · intro j h aj
          have eq := Fin.succ_inj.mp (ae.symm.trans aj)
          exact simple w ((h.trans ((congrArg support eq.symm).trans he.symm)) ▸ e)
  apply countHits (fun a j => Matches (dnf j) (C a))
  · exact fun a => (rep _).mpr (covers a)
  · intro a b j ha hb
    have pos : Covers edge (dnf j).positive :=
      (rep _).mp ⟨j, fun _ h => h, fun v neg h => ha.2 v neg (ha.1 v h)⟩
    have agree : ∀ i : Fin k, a = i.succ ∨ b = i.succ → a = b := by
      intro i h
      cases pos _ _ (adj i) with
      | inl hl => exact ((ha.1 _ hl).1 i rfl).trans ((hb.1 _ hl).1 i rfl).symm
      | inr hs => exact False.elim (h.elim ((ha.1 _ hs).2 i rfl) ((hb.1 _ hs).2 i rfl))
    rcases splitIndex a with h | ⟨i, h⟩
    · rcases splitIndex b with g | ⟨i, g⟩
      · exact h.trans g.symm
      · exact agree i (Or.inr g)
    · exact agree i (Or.inl h)

#print axioms supportLowerBound

def Connected (edge : V → V → Prop) : Prop :=
  ∀ S : V → Prop, (∃ v, S v) → (∀ v w, S v → edge v w → S w) → ∀ w, S w

def HasLeaf (edge : V → V → Prop) (v : V) : Prop :=
  ∃ w, edge w v ∧ ∀ u, edge w u → u = v

/-- In a connected graph with at least three vertices, an edge joining
    two leaves would form a whole connected component. Connectedness here
    says that any inhabited set closed under adjacency is the whole graph.
    The size assumption asks for a vertex outside every pair. -/
theorem connectedSupportLowerBound [DecidableEq V] (rep : Represents edge dnf)
    (sym : ∀ v w, edge v w → edge w v) (simple : ∀ v, ¬ edge v v)
    (connected : Connected edge)
    (third : ∀ v w : V, ∃ z, z ≠ v ∧ z ≠ w)
    (support leaf : Fin k → V)
    (distinct : ∀ i j, support i = support j → i = j)
    (adj : ∀ i, edge (leaf i) (support i))
    (only : ∀ i v, edge (leaf i) v → v = support i) : k+1 ≤ n := by
  apply supportLowerBound rep sym simple support leaf distinct _ adj only
  intro i j eq
  obtain ⟨z, zl, zs⟩ := third (leaf i) (support i)
  let pair := fun v => v = leaf i ∨ v = support i
  have closed : ∀ v w, pair v → edge v w → pair w := by
    intro v w hv e
    cases hv with
    | inl h => exact Or.inr (only i w (h ▸ e))
    | inr h =>
      have other := only j (leaf i) (eq ▸ sym _ _ (adj i))
      exact Or.inl ((only j w ((h.trans eq) ▸ e)).trans other.symm)
  exact (connected pair ⟨leaf i, Or.inl rfl⟩ closed z).elim zl zs

#print axioms connectedSupportLowerBound

private def consWitness (x : V) (f : Fin k → V) : Fin (k+1) → V
  | ⟨0, _⟩ => x
  | ⟨j+1, h⟩ => f ⟨j, Nat.lt_of_succ_lt_succ h⟩

private theorem finiteWitnesses (R : Fin k → V → Prop) (each : ∀ i, ∃ v, R i v) :
    ∃ f : Fin k → V, ∀ i, R i (f i) := by
  induction k with
  | zero => exact ⟨fun i => Fin.elim0 i, fun i => Fin.elim0 i⟩
  | succ k ih =>
    obtain ⟨x, hx⟩ := each first
    obtain ⟨f, hf⟩ := ih (fun i => R i.succ) (fun i => each i.succ)
    refine ⟨consWitness x f, ?_⟩
    intro i
    rcases splitIndex i with rfl | ⟨j, rfl⟩
    · exact hx
    · exact hf j

/-- Every n-term DNF representing the graph CNF has n ≥ k+1 whenever k
    distinct vertices have a leaf neighbor. In particular one may enumerate
    every support vertex in a finite graph. The proof constructs the list
    of leaf witnesses from the separate existence hypotheses. -/
theorem dnfTermsGeSupportPlusOne [DecidableEq V] (rep : Represents edge dnf)
    (sym : ∀ v w, edge v w → edge w v) (simple : ∀ v, ¬ edge v v)
    (connected : Connected edge)
    (third : ∀ v w : V, ∃ z, z ≠ v ∧ z ≠ w)
    (support : Fin k → V)
    (distinct : ∀ i j, support i = support j → i = j)
    (hasLeaf : ∀ i, HasLeaf edge (support i)) : k+1 ≤ n := by
  obtain ⟨leaf, h⟩ := finiteWitnesses
    (fun i w => edge w (support i) ∧ ∀ v, edge w v → v = support i) hasLeaf
  exact connectedSupportLowerBound rep sym simple connected third support leaf distinct
    (fun i => (h i).1) (fun i => (h i).2)

#print axioms dnfTermsGeSupportPlusOne

end ProjectPNP.GraphDNF
