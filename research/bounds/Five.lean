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

-- Appended to the reviewed GraphDNF.lean by scripts/check_five.py.
namespace ProjectPNP.GraphDNF
universe u
variable {V : Type u} {n k q : Nat} {edge : V → V → Prop} {dnf : Fin n → Term V}

private theorem gap {a b : Nat} (h : a ≤ b) : ∃ t, b = a+t := by
  induction h with
  | refl => exact ⟨0,rfl⟩
  | step _ ih =>
    obtain ⟨t,e⟩ := ih
    exact ⟨t+1, congrArg Nat.succ e⟩

private theorem cancelL {a b c : Nat} (h : a+b = a+c) : b=c := by
  induction a with
  | zero => exact (Nat.zero_add b).symm.trans (h.trans (Nat.zero_add c))
  | succ a ih =>
    exact ih (Nat.succ.inj ((Nat.succ_add a b).symm.trans (h.trans (Nat.succ_add a c))))

theorem bound48 [DecidableEq V] (rep : Represents edge dnf)
    (sym : ∀ v w, edge v w → edge w v) (simple : ∀ v, ¬ edge v v)
    (connected : Connected edge) (third : ∀ v w : V, ∃ z, z ≠ v ∧ z ≠ w)
    (s : Fin k → V) (distinct : ∀ i j, s i = s j → i = j)
    (leaves : ∀ i, HasLeaf edge (s i))
    (c : Fin q → V) (inj : ∀ i j, c i = c j → i = j)
    (twins : ∀ i j v, (v = c i ∨ edge (c i) v) → (v = c j ∨ edge (c j) v)) :
    k + q ≤ n := by
  by_cases small : q ≤ 1
  · exact Nat.le_trans (Nat.add_le_add_left small k)
      (dnfTermsGeSupportPlusOne rep sym simple connected third s distinct leaves)
  obtain ⟨l, h⟩ := finiteWitnesses
    (fun i w => edge w (s i) ∧ ∀ v, edge w v → v = s i) leaves
  have dis : ∀ i j, s i ≠ l j := by
    intro i j eq
    obtain ⟨z, zl, zs⟩ := third (l i) (s i)
    have closed : ∀ v w, v = l i ∨ v = s i → edge v w → w = l i ∨ w = s i := by
      intro v w hv e
      rcases hv with rfl | rfl
      · exact Or.inr ((h i).2 w e)
      · exact Or.inl (((h j).2 w (eq ▸ e)).trans
          ((h j).2 (l i) (eq ▸ sym _ _ (h i).1)).symm)
    exact (connected _ ⟨l i, Or.inl rfl⟩ closed z).elim zl zs
  have apart : ∀ i j, s i ≠ c j := by
    intro i j eq
    have same : ∀ b, c b = s i := by
      intro b
      rcases twins j b (l i) (Or.inr (eq ▸ sym _ _ (h i).1)) with e | e
      · have ne : b ≠ j := fun bj => dis i i (eq.trans ((congrArg c bj.symm).trans e.symm))
        rcases twins b j (c b) (Or.inl rfl) with u | u
        · exact False.elim (ne (inj _ _ u))
        -- A true twin leaf and its support would be an isolated edge.
        obtain ⟨z, zl, zs⟩ := third (l i) (s i)
        have cl : ∀ v w, v = l i ∨ v = s i → edge v w → w = l i ∨ w = s i := by
          intro v w hv a
          rcases hv with rfl | rfl
          · exact Or.inr ((h i).2 w a)
          rcases twins j b w (Or.inr (eq ▸ a)) with t | t
          · exact Or.inl (t.trans e.symm)
          · exact Or.inr ((h i).2 w (e.symm ▸ t))
        exact False.elim ((connected _ ⟨l i, Or.inl rfl⟩ cl z).elim zl zs)
      · exact (h i).2 _ (sym _ _ e)
    have two := Nat.lt_of_not_ge small
    have bad := inj ⟨0,Nat.lt_trans Nat.zero_lt_one two⟩ ⟨1,two⟩ ((same _).trans (same _).symm)
    exact Nat.zero_ne_one (congrArg Fin.val bad)
  let C := fun (a : Fin (k+q)) (v : V) =>
    (∀ i, v = l i → a.val = i.val) ∧ (∀ i, v = s i → a.val ≠ i.val) ∧
    (∀ j, v = c j → a.val ≠ k+j.val)
  have cov : ∀ a, Covers edge (C a) := by
    intro a v w e
    by_cases hv : C a v
    · exact Or.inl hv
    right
    constructor
    · intro i eq
      have vs := (h i).2 v (eq ▸ sym _ _ e)
      apply Decidable.byContradiction
      intro ne
      apply hv
      exact ⟨fun j u => False.elim (dis i j (vs.symm.trans u)),
        fun j u => (distinct i j (vs.symm.trans u)) ▸ ne,
        fun j u => False.elim (apart i j (vs.symm.trans u))⟩
    constructor
    · intro i eq ai
      apply hv
      refine ⟨?_,?_,?_⟩
      · intro j u
        exact (distinct i j (eq.symm.trans ((h j).2 w (u ▸ e)))) ▸ ai
      · intro j u aj
        have ij : i = j := Fin.ext (ai.symm.trans aj)
        exact simple w ((u.trans ((congrArg s ij.symm).trans eq.symm)) ▸ e)
      · intro j _ aj
        exact Nat.not_le_of_gt i.isLt ((ai.symm.trans aj).symm ▸ Nat.le_add_right k j.val)
    · intro j eq aj
      apply hv
      refine ⟨?_,?_,?_⟩
      · intro i u
        exact False.elim (apart i j (((h i).2 w (u ▸ e)).symm.trans eq))
      · intro i _ ai
        exact Nat.not_le_of_gt i.isLt ((ai.symm.trans aj).symm ▸ Nat.le_add_right k j.val)
      · intro t u at'
        have tj : t = j := Fin.ext (cancelL (at'.symm.trans aj))
        exact simple w ((u.trans ((congrArg c tj).trans eq.symm)) ▸ e)
  apply countHits (fun a j => Matches (dnf j) (C a))
  · intro a; apply (rep _).mpr; solve_by_elim
  intro a b j ha hb
  have pos : Covers edge (dnf j).positive :=
    (rep _).mp ⟨j, fun _ h => h, fun v neg h => ha.2 v neg (ha.1 v h)⟩
  have lower : ∀ i, a.val = (i : Fin k).val ∨ b.val = i.val → a = b := by
    intro i u
    rcases pos _ _ (h i).1 with t | t
    · exact Fin.ext (((ha.1 _ t).1 i rfl).trans ((hb.1 _ t).1 i rfl).symm)
    exact False.elim (u.elim ((ha.1 _ t).2.1 i rfl) ((hb.1 _ t).2.1 i rfl))
  by_cases x : a.val < k
  · exact lower ⟨_,x⟩ (Or.inl rfl)
  by_cases y : b.val < k
  · exact lower ⟨_,y⟩ (Or.inr rfl)
  obtain ⟨ia,ax⟩ := gap (Nat.le_of_not_lt x)
  obtain ⟨ib,by'⟩ := gap (Nat.le_of_not_lt y)
  let i : Fin q := ⟨ia,Nat.lt_of_add_lt_add_left (Nat.lt_of_le_of_lt (Nat.le_of_eq ax.symm) a.isLt)⟩
  let t : Fin q := ⟨ib,Nat.lt_of_add_lt_add_left (Nat.lt_of_le_of_lt (Nat.le_of_eq by'.symm) b.isLt)⟩
  rcases twins i t (c i) (Or.inl rfl) with eq | e
  · have u := congrArg Fin.val (inj _ _ eq)
    dsimp [i,t] at u
    exact Fin.ext (ax.trans ((congrArg (Nat.add k) u).trans by'.symm))
  rcases pos _ _ e with z | z
  · exact False.elim ((hb.1 _ z).2.2 t rfl by')
  · exact False.elim ((ha.1 _ z).2.2 i rfl ax)

#print axioms bound48

-- Necessary state observations for a proper cut. All unspecified bits are one.
-- single v records a single zero, pair v w records two zeros.
structure Cut (E : V → V → Prop) (size width : Nat) where
  pre : V → Prop
  enumerate : Fin size → V
  inside : ∀ i, pre (enumerate i)
  inject : ∀ i j, enumerate i = enumerate j → i=j
  cross : ∃ a b, pre a ∧ ¬pre b ∧ E a b
  empty : Fin width
  single : V → Fin width
  pair : V → V → Fin width
  accept : Fin width → Prop
  rejectOne : Fin width → V → Prop
  good : accept empty
  goodOne : ∀ v, pre v → accept (single v)
  bad : ∀ v w, pre v → pre w → E v w → ¬accept (pair v w)
  none : ∀ w, ¬pre w → ¬rejectOne empty w
  test : ∀ v w, pre v → ¬pre w → (rejectOne (single v) w ↔ E v w)

private theorem three {w : Nat} (a b c : Fin w) (ab : a ≠ b) (ac : a ≠ c) (bc : b ≠ c) :
    3 ≤ w := by
  let f : Fin 3 → Fin w := fun i => if i.val = 0 then a else if i.val = 1 then b else c
  apply countHits (fun i j => f i = j)
  · exact fun i => ⟨_,rfl⟩
  intro i j _ hi hj
  have h := hi.trans hj.symm
  have cases3 : ∀ v : Fin 3, v = first ∨ v = first.succ ∨ v = first.succ.succ := by
    intro v
    rcases splitIndex v with e | ⟨x,rfl⟩
    · exact Or.inl e
    rcases splitIndex x with rfl | ⟨y,rfl⟩
    · exact Or.inr (Or.inl rfl)
    rcases splitIndex y with rfl | ⟨z,_⟩
    · exact Or.inr (Or.inr rfl)
    exact Fin.elim0 z
  rcases cases3 i with rfl | rfl | rfl <;> rcases cases3 j with rfl | rfl | rfl
  · rfl
  · exact False.elim (ab h)
  · exact False.elim (ac h)
  · exact False.elim (ab h.symm)
  · rfl
  · exact False.elim (bc h)
  · exact False.elim (ac h.symm)
  · exact False.elim (bc h.symm)
  · rfl

def TwinLimit (E : V → V → Prop) (t : Nat) :=
  ∀ {r : Nat} (f : Fin r → V), (∀ i j, f i = f j → i=j) →
    (∀ i j v, E (f i) v → E (f j) v) → r ≤ t

private theorem cutWidth {w t : Nat} (C : Cut edge k w)
    (total : ∀ v, ∃ u, edge v u) (cap : TwinLimit edge t) :
    2 ≤ w ∧ (t < k → 3 ≤ w) := by
  obtain ⟨a,b,pa,pb,e⟩ := C.cross
  have sep : C.empty ≠ C.single a := by
    intro eq
    exact C.none b pb (eq.symm ▸ ((C.test a b pa pb).mpr e))
  constructor
  · cases w with
    | zero => exact Fin.elim0 C.empty
    | succ w =>
      cases w with
      | zero => exact False.elim (sep (Fin.ext ((Nat.eq_zero_of_le_zero (Nat.le_of_lt_succ C.empty.isLt)).trans
          (Nat.eq_zero_of_le_zero (Nat.le_of_lt_succ (C.single a).isLt)).symm)))
      | succ => exact Nat.succ_le_succ (Nat.succ_le_succ (Nat.zero_le _))
  intro large
  apply Decidable.byContradiction
  intro thin
  have independent : ∀ v u, C.pre v → edge v u → ¬C.pre u := by
    intro v u pv vu pu
    have bad := C.bad v u pv pu vu
    exact thin (three _ _ (C.pair v u) sep (fun h => bad (h ▸ C.good))
      (fun h => bad (h ▸ C.goodOne a pa)))
  have equal : ∀ v, C.pre v → C.single a = C.single v := by
    intro v pv
    obtain ⟨u,vu⟩ := total v
    have pu := independent v u pv vu
    apply Decidable.byContradiction
    intro diff
    exact thin (three _ _ _ sep (fun h => C.none u pu
      (h.symm ▸ ((C.test v u pv pu).mpr vu))) diff)
  apply Nat.not_le_of_gt large
  apply cap C.enumerate C.inject
  intro i j v ev
  have pv := independent _ _ (C.inside i) ev
  have eq := (equal _ (C.inside i)).symm.trans (equal _ (C.inside j))
  exact (C.test _ v (C.inside j) pv).mp
    (eq ▸ ((C.test _ v (C.inside i) pv).mpr ev))

private theorem minR {a b : Nat} (h : b ≤ a) : min a b = b := by
  change (if a ≤ b then a else b) = b
  by_cases p : a ≤ b
  · exact (if_pos p).trans (Nat.le_antisymm p h)
  · exact if_neg p

def sumLayers (w : Nat → Nat) : Nat → Nat
  | 0 => 0
  | i+1 => sumLayers w i + w (i+1)

-- n+1 variables, n proper nonempty layers, one root and two outputs.
theorem bound60 (w : Nat → Nat) (cuts : ∀ i, 0 < i → i ≤ n → Cut edge i (w i))
    (total : ∀ v, ∃ u, edge v u) (cap : TwinLimit edge k) :
    3*(n+1) ≤ sumLayers w n + 3 + k := by
  have lem : ∀ i, i ≤ n → 3*i ≤ sumLayers w i + min i k := by
    intro i
    induction i with
    | zero => exact fun _ => Nat.zero_le _
    | succ i ih =>
      intro le
      have h := ih (Nat.le_of_succ_le le)
      have u := cutWidth (cuts _ (Nat.succ_pos i) le) total cap
      rw [Nat.mul_succ, sumLayers]
      by_cases lt : i < k
      · rw [Nat.min_eq_left (Nat.le_of_lt lt)] at h
        rw [Nat.min_eq_left lt, Nat.add_right_comm]
        exact Nat.le_trans (Nat.add_le_add_right h 3)
          (by rw [Nat.add_succ (sumLayers w i), Nat.succ_add]; exact Nat.add_le_add_left (Nat.succ_le_succ u.1) _)
      · have l := Nat.le_of_not_lt lt
        rw [minR l] at h
        rw [minR (Nat.le_succ_of_le l), Nat.add_right_comm]
        apply Nat.add_le_add; · assumption
        apply u.2; solve_by_elim [Nat.lt_succ_of_le]
  rw [Nat.mul_succ, Nat.add_right_comm (sumLayers w n)]
  exact Nat.add_le_add_right (Nat.le_trans (lem n (Nat.le_refl _))
    (Nat.add_le_add_left (show min n k ≤ k from by cases Nat.le_total n k with | inl h => rw [Nat.min_eq_left h]; exact h | inr h => rw [minR h]; exact Nat.le_refl _) _)) 3

#print axioms bound60

theorem bound31 (w : Nat → Nat) (cuts : ∀ i, 0 < i → i ≤ n → Cut edge i (w i))
    (total : ∀ v, ∃ u, edge v u) (sym : ∀ v u, edge v u → edge u v)
    (degree : ∀ v {r : Nat} (f : Fin r → V), (∀ i j, f i = f j → i=j) →
      (∀ i, edge v (f i)) → r ≤ k) :
    3*(n+1) ≤ sumLayers w n + 3 + k := by
  apply bound60 w cuts total
  intro r f inj twins
  cases r with
  | zero => exact Nat.zero_le _
  | succ r =>
    obtain ⟨v,h⟩ := total (f first)
    apply degree v f inj; intro i; apply sym; solve_by_elim [twins]

-- A binary code on an enumerated cover. D is the number of distinct minimal covers.
private def code (f : V → Bool) : List V → Nat
  | [] => 0
  | x::xs => (if f x then 2^xs.length else 0) + code f xs

private theorem boundedCode (f : V → Bool) (xs : List V) : code f xs < 2^xs.length := by
  induction xs with
  | nil => exact Nat.zero_lt_one
  | cons a xs ih =>
    rw [code,List.length_cons,Nat.pow_succ,Nat.mul_two]
    by_cases p : f a = true
    · rw [if_pos p]
      exact Nat.add_lt_add_left ih _
    rw [if_neg p,Nat.zero_add]
    exact Nat.lt_of_lt_of_le ih (Nat.le_add_right _ _)

private theorem codeEq (f g : V → Bool) (xs : List V) (h : code f xs = code g xs) :
    ∀ v, v ∈ xs → f v = g v := by
  induction xs with
  | nil => intro v hv; cases hv
  | cons a xs ih =>
    rw [code,code] at h
    have eq : f a = g a := by
      cases x : f a <;> cases y : g a
      · rfl
      · rw [x,y,if_neg Bool.false_ne_true,if_pos rfl,Nat.zero_add] at h
        exact False.elim (Nat.not_le_of_gt (boundedCode f xs)
          (Nat.le_trans (Nat.le_add_right _ _) (Nat.le_of_eq h.symm)))
      · rw [x,y,if_neg Bool.false_ne_true,if_pos rfl,Nat.zero_add] at h
        exact False.elim (Nat.not_le_of_gt (boundedCode g xs)
          (Nat.le_trans (Nat.le_add_right _ _) (Nat.le_of_eq h)))
      · rfl
    rw [eq] at h
    intro v hv
    cases hv with
    | head => exact eq
    | tail _ hv => exact ih (cancelL h) v hv

def Counted (E : V → V → Prop) (F : Fin n → V → Bool) :=
  (∀ i, MinimalCover E (fun v => F i v = true)) ∧
  (∀ i j, (∀ v, F i v = F j v) → i=j)

private theorem encodeCover (F : Fin n → V → Bool) (family : Counted edge F)
    (xs : List V) (cov : Covers edge (fun v => v ∈ xs)) :
    n ≤ 2^xs.length := by
  let idx := fun i => (⟨code (F i) xs, boundedCode (F i) xs⟩ : Fin (2^xs.length))
  apply countHits (fun i j => idx i = j)
  · exact fun i => ⟨_,rfl⟩
  intro i j _ hi hj
  have incl : ∀ a b, idx a = idx b → ∀ v, F a v = true → F b v = true := by
    intro a b eq
    have agree := codeEq (F a) (F b) xs (congrArg Fin.val eq)
    intro v hv
    refine ((family.1 a).2 (fun v => F a v = true ∧ F b v = true) ?_ (fun _ h => h.1) v hv).2
    intro x y e
    rcases cov x y e with hx | hy
    · rcases (family.1 a).1 x y e with p | p
      · exact Or.inl ⟨p,(agree x hx).symm.trans p⟩
      rcases (family.1 b).1 x y e with q | q
      · exact Or.inl ⟨(agree x hx).trans q,q⟩
      exact Or.inr ⟨p,q⟩
    · rcases (family.1 a).1 x y e with p | p
      · rcases (family.1 b).1 x y e with q | q
        · exact Or.inl ⟨p,q⟩
        exact Or.inr ⟨(agree y hy).trans q,q⟩
      exact Or.inr ⟨p,(agree y hy).symm.trans p⟩
  apply family.2
  intro v
  have e := hi.trans hj.symm
  cases a : F i v <;> cases b : F j v
  · rfl
  · exact a.symm.trans (incl j i e.symm v b)
  · exact (incl i j e v a).symm.trans b
  · rfl

theorem bound49 (F : Fin n → V → Bool) (family : Counted edge F)
    [DecidableEq V] (hub : V) (rest : List V) (m high : Nat) (size : rest.length + high = m)
    (pick : ∀ u v, edge u v → u ≠ hub → v ≠ hub → u ∈ rest ∨ v ∈ rest) :
    n ≤ 2^(rest.length+1) ∧ rest.length+1+high = m+1 := by
  constructor
  · apply encodeCover F family (hub::rest)
    intro u v e
    exact by
      by_cases a : u = hub
      · subst u; solve_by_elim [Or.inl, List.Mem.head]
      by_cases b : v = hub
      · exact Or.inr (b.symm ▸ List.Mem.head _)
      exact (pick u v e a b).elim (fun h => Or.inl (.tail _ h)) (fun h => Or.inr (.tail _ h))
  · exact (Nat.add_right_comm _ _ _).trans (congrArg Nat.succ size)

theorem bound95 (F : Fin n → V → Bool) (family : Counted edge F)
    (sym : ∀ v w, edge v w → edge w v)
    (connected : Connected edge) (third : ∀ v w : V, ∃ z, z ≠ v ∧ z ≠ w)
    (xs : List V) (outside : ∀ u, u ∉ xs → ∀ v w, edge u v → edge u w → v=w)
    [DecidablePred (fun v => v ∈ xs)] : n ≤ 2^xs.length := by
  apply encodeCover F family xs
  intro u v e
  by_cases a : u ∈ xs
  · solve_by_elim [Or.inl, Or.inr]
  by_cases b : v ∈ xs
  · exact Or.inr b
  obtain ⟨z,zu,zv⟩ := third u v
  have cl : ∀ x y, x=u ∨ x=v → edge x y → y=u ∨ y=v := by
    intro x y h t
    rcases h with rfl | rfl
    · exact Or.inr (outside _ a _ _ t e)
    exact Or.inl (outside _ b _ _ t (sym _ _ e))
  exact False.elim ((connected _ ⟨u,Or.inl rfl⟩ cl z).elim zu zv)

#print axioms bound31
#print axioms bound49
#print axioms bound95
end ProjectPNP.GraphDNF
