namespace Distance
variable {n : Nat}
-- Pigeonhole lemma reused from GraphDNF.lean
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

variable {V : Type} {m : Nat} {E : V → V → Prop}
def Far (E : V → V → Prop) (a b : V) :=
  a ≠ b ∧ ¬ E a b ∧ (∀ x, E a x → ¬ E x b) ∧
    ∃ x y, E a x ∧ E x y ∧ E y b
def W (E : V → V → Prop) (x a y : V) :=
  E x a ∧ E x y ∧ a ≠ y ∧ ¬ E a y
def B (E : V → V → Prop) (x y b : V) :=
  E x y ∧ E y b ∧ x ≠ b ∧ ¬ E x b

-- A wedge is indexed once, irrespective of the order of its endpoints.
def Same (a b c d : V) := (a=c ∧ b=d) ∨ (a=d ∧ b=c)
theorem swapUnique {a b c d y : V} (h : Same a y c d) (g : Same b y c d) : a=b := by
  unfold Same at *
  rcases h with ⟨h1,h2⟩|⟨h1,h2⟩ <;> rcases g with ⟨g1,g2⟩|⟨g1,g2⟩ <;> subst_vars <;> rfl

-- m ordered distance-three pairs. n slots, one per wedge and
-- boundary edge at the same center (sum of local products).
theorem bound100 (sym : ∀ a b, E a b → E b a)
    (p q : Fin m → V) (far : ∀ i, Far E (p i) (q i))
    (inj : ∀ i j, p i = p j → q i = q j → i=j)
    (u v t z : Fin n → V)
    (slots : ∀ x a y r b, W E x a y → B E x r b →
      ∃ j, Same a y (u j) (v j) ∧ r=t j ∧ b=z j) : m ≤ n := by
  apply countHits (fun i j => Same (p i) (t j) (u j) (v j) ∧ q i=z j)
  · intro i
    obtain ⟨_,na,short,x,y,h,k,l⟩ := far i
    have w : W E x (p i) y :=
      ⟨sym _ _ h,k,fun eq => na (eq.symm ▸ l),fun e => short y e l⟩
    have b : B E x y (q i) := ⟨k,l,fun eq => na (eq ▸ h),short x h⟩
    obtain ⟨j,a,e,f⟩ := slots x _ _ _ _ w b
    exact ⟨j,e ▸ a,f⟩
  intro i k j a b
  obtain ⟨h,k'⟩ := a; obtain ⟨g,m'⟩ := b; apply inj <;> first | solve_by_elim only [swapUnique,h,g] | solve_by_elim only [Eq.trans,Eq.symm,k',m']

-- Encode each boundary edge as (neighbor, endpoint) and each
-- distance-three vertex as (root, endpoint).
def Item (E : V → V → Prop) (r a b : V) :=
  B E r a b ∨ (a=r ∧ Far E r b)

def Code (E : V → V → Prop) (r a b x u v : V) :=
  (E r x ∧ a=x ∧ Same r b u v) ∨
  (¬ E r x ∧ a=r ∧ ∃ y, E r y ∧ ¬ E r b ∧ Same y b u v)

theorem decode {r a b c d x u v : V}
    (h : Code E r a b x u v) (g : Code E r c d x u v) : a=c ∧ b=d := by
  rcases h with ⟨e,i,f⟩|⟨e,i,y,j,k,f⟩ <;>
    rcases g with ⟨o,l,t⟩|⟨o,l,w,s,q,t⟩
  · refine ⟨i.trans l.symm,?_⟩
    unfold Same at *
    rcases f with ⟨f1,f2⟩|⟨f1,f2⟩ <;> rcases t with ⟨t1,t2⟩|⟨t1,t2⟩ <;> subst_vars <;> rfl
  · exact False.elim (o e)
  · exact False.elim (e o)
  refine ⟨i.trans l.symm,?_⟩
  unfold Same at *
  rcases f with ⟨f1,f2⟩|⟨f1,f2⟩ <;> rcases t with ⟨t1,t2⟩|⟨t1,t2⟩ <;> subst_vars <;> first | rfl | contradiction

theorem bound98 (sym : ∀ a b, E a b → E b a) (r : V)
    (p q : Fin m → V) (valid : ∀ i, Item E r (p i) (q i))
    (inj : ∀ i j, p i=p j → q i=q j → i=j)
    (x u v : Fin n → V)
    (slots : ∀ y a b, W E y a b → ∃ j, y=x j ∧ Same a b (u j) (v j)) : m ≤ n := by
  apply countHits (fun i j => Code E r (p i) (q i) (x j) (u j) (v j))
  · intro i
    rcases valid i with ⟨e,f,g,h⟩|⟨a,_,na,short,y,z,e,f,g⟩
    · obtain ⟨j,k,l⟩ := slots (p i) r (q i) ⟨sym _ _ e,f,g,h⟩
      exact ⟨j,.inl ⟨k ▸ e,k,l⟩⟩
    have w : W E z y (q i) :=
      ⟨sym _ _ f,g,fun eq => na (eq ▸ e),short y e⟩
    obtain ⟨j,k,l⟩ := slots _ _ _ w
    have ne : ¬ E r z := fun ez => short z ez g
    exact ⟨j,.inr ⟨k ▸ ne,a,y,e,na,l⟩⟩
  intro i k j a b
  have h := decode a b; obtain ⟨u',v'⟩ := h; apply inj <;> assumption

#print axioms bound98
#print axioms bound100
end Distance
