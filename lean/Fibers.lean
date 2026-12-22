namespace Fibers
open Classical
noncomputable section
variable {V : Type} (E : V → V → Prop) (S : V → Prop)
abbrev SetV (α : Type) := α → Prop
def ind (H A : SetV V) := ∀ x, A x → H x ∧ ∀ y, A y → ¬ E x y
def mis (H A : SetV V) := ind E H A ∧ ∀ x, H x → ¬ A x → ∃ y, A y ∧ E x y
def allV : SetV V := fun _ => True
def tr (M : SetV V) : SetV V := fun x => M x ∧ S x
def remV (A : SetV V) : SetV V := fun x => ¬ S x ∧ ∀ y, A y → ¬ E x y
def outside (M : SetV V) : SetV V := fun x => M x ∧ ¬ S x
def join (A T : SetV V) : SetV V := fun x => A x ∨ T x
def leaves := ∀ x, S x → ∃ l, ¬ S l ∧ E x l ∧ ∀ y, E l y → y = x
variable {E S} {A T M H : SetV V}
theorem traceInd (h : mis E allV M) : ind E S (tr S M) :=
  fun x hx => ⟨hx.2, fun y hy => (h.1 x hx.1).2 y hy.1⟩

theorem split (h : mis E allV M) (eq : tr S M = A) :
    mis E (remV E S A) (outside S M) := by
  subst A
  refine ⟨fun x hx => ⟨⟨hx.2, fun y hy => (h.1 x hx.1).2 y hy.1⟩,
    fun y hy => (h.1 x hx.1).2 y hy.1⟩, ?_⟩
  intro x hx n
  obtain ⟨y,hy,e⟩ := h.2 x trivial (fun m => n ⟨m,hx.1⟩)
  exact ⟨y,⟨hy,fun s => hx.2 y ⟨hy,s⟩ e⟩,e⟩

theorem merge (sym : ∀ x y, E x y → E y x) (leaf : leaves E S)
    (a : ind E S A) (t : mis E (remV E S A) T) :
    mis E allV (join A T) ∧ tr S (join A T) = A := by
  refine ⟨⟨?_,?_⟩,?_⟩
  · intro x hx
    refine ⟨trivial,?_⟩
    intro y hy e
    rcases hx with h|h <;> rcases hy with j|j
    · exact (a x h).2 y j e
    · exact (t.1 y j).1.2 x h (sym _ _ e)
    · exact (t.1 x h).1.2 y j e
    · exact (t.1 x h).2 y j e
  · intro x _ n
    by_cases s : S x
    · obtain ⟨l,o,e,u⟩ := leaf x s
      have r : remV E S A l := ⟨o,fun y hy ey => n (.inl (u y ey ▸ hy))⟩
      by_cases j : T l
      · exact ⟨l,.inr j,e⟩
      obtain ⟨y,hy,ey⟩ := t.2 l r j
      exact False.elim (n (.inr (u y ey ▸ hy)))
    by_cases b : ∃ y, A y ∧ E x y
    · obtain ⟨y,hy,e⟩ := b
      exact ⟨y,.inl hy,e⟩
    obtain ⟨y,hy,e⟩ := t.2 x ⟨s,fun y hy e => b ⟨y,hy,e⟩⟩ (fun j => n (.inr j))
    exact ⟨y,.inr hy,e⟩
  · funext x
    apply propext
    exact ⟨fun h => h.1.elim id (fun j => False.elim ((t.1 x j).1.1 h.2)),
      fun h => ⟨.inl h,(a x h).1⟩⟩

theorem extend (sym : ∀ x y, E x y → E y x) (loop : ∀ x, ¬ E x x)
    (vs : List V) (a : ind E H A) :
    ∃ B, ind E H B ∧ (∀ x, A x → B x) ∧
      ∀ x ∈ vs, H x → ¬ B x → ∃ y, B y ∧ E x y := by
  induction vs generalizing A with
  | nil => exact ⟨A,a,fun _ h => h,by simp⟩
  | cons x xs ih =>
    have step : ∃ C, ind E H C ∧ (∀ y, A y → C y) ∧
        (H x → ¬ C x → ∃ y, C y ∧ E x y) := by
      by_cases ok : H x ∧ ∀ y, A y → ¬ E x y
      · refine ⟨fun y => y = x ∨ A y,?_,fun _ h => .inr h,fun _ n => False.elim (n (.inl rfl))⟩
        intro y hy
        rcases hy with rfl|h
        · exact ⟨ok.1, fun z hz e => hz.elim (fun eq => loop y (eq ▸ e)) (fun j => ok.2 z j e)⟩
        exact ⟨(a y h).1,fun z hz e => hz.elim (fun eq => ok.2 y h (sym _ _ (eq ▸ e)))
          (fun j => (a y h).2 z j e)⟩
      refine ⟨A,a,fun _ h => h,?_⟩
      intro hx _
      exact byContradiction fun n => ok ⟨hx,fun y j e => n ⟨y,j,e⟩⟩
    obtain ⟨C,c,i,d⟩ := step
    obtain ⟨B,b,j,f⟩ := ih c
    refine ⟨B,b,fun y h => j y (i y h),?_⟩
    intro y hy h n
    rcases List.mem_cons.mp hy with rfl|m
    · obtain ⟨z,hz,e⟩ := d h (fun k => n (j _ k))
      exact ⟨z,j z hz,e⟩
    exact f y m h n

structure UniverseV (V : Type) where
  vertices : List V
  full : ∀ x, x ∈ vertices
  sets : List (SetV V)
  complete : ∀ x, x ∈ sets
  unique : sets.Nodup

variable (U : UniverseV V)
def enum (p : SetV V → Prop) := U.sets.filter fun x => decide (p x)
@[simp] theorem memE {p : SetV V → Prop} : A ∈ enum U p ↔ p A := by
  simp [enum, U.complete]
theorem nodupE (p : SetV V → Prop) : (enum U p).Nodup :=
  List.Pairwise.filter _ U.unique

theorem injLen {α : Type} (f : α → α) (l r : List α) (nd : l.Nodup)
    (maps : ∀ x ∈ l, f x ∈ r) (inj : ∀ x ∈ l, ∀ y ∈ l, f x = f y → x = y) :
    l.length ≤ r.length := by
  induction l generalizing r with
  | nil => simp
  | cons x xs ih =>
    obtain ⟨notin,d⟩ := List.nodup_cons.mp nd
    have h := maps x (by simp)
    have sub : ∀ y ∈ xs, f y ∈ r.erase (f x) := by
      intro y hy
      have ne : f y ≠ f x := fun eq => notin (inj y (by simp [hy]) x (by simp) eq ▸ hy)
      exact (List.mem_erase_of_ne ne).mpr (maps y (by simp [hy]))
    have k := ih _ d sub (fun y hy z hz => inj y (by simp [hy]) z (by simp [hz]))
    rw [List.length_erase_of_mem h] at k
    have := List.length_pos_of_mem h
    simp only [List.length_cons]
    omega

def m (E : V → V → Prop) (H : SetV V) := (enum U (mis E H)).length
def fiber (S A : SetV V) (l : List (SetV V)) :=
  l.filter fun x => decide (tr S x = A)
theorem equalFiber (sym : ∀ x y, E x y → E y x) (leaf : leaves E S)
    (a : ind E S A) :
    (fiber S A (enum U (mis E allV))).length = m U E (remV E S A) := by
  have h : ∀ x, x ∈ fiber S A (enum U (mis E allV)) ↔ mis E allV x ∧ tr S x = A := by
    simp [fiber]
  have back : ∀ x, tr S x = A → join A (outside S x) = x := by
    intro x eq
    subst A
    funext v
    simp [join,tr,outside]
    by_cases j : S v <;> simp [j]
  have forth : ∀ x, mis E (remV E S A) x → outside S (join A x) = x := by
    intro x hx
    funext v
    exact propext ⟨fun p => p.1.elim (fun j => False.elim (p.2 (a v j).1)) id,
      fun j => ⟨.inr j,(hx.1 v j).1.1⟩⟩
  unfold m
  apply Nat.le_antisymm
  · apply injLen (outside S) _ _ (List.Pairwise.filter _ (nodupE U _))
    · intro x hx
      obtain ⟨j,k⟩ := (h x).mp hx
      exact (memE U).mpr (split j k)
    intro x hx y hy e
    exact (back x ((h x).mp hx).2).symm.trans ((congrArg (join A) e).trans (back y ((h y).mp hy).2))
  apply injLen (join A) _ _ (nodupE U _)
  · exact fun x hx => (h _).mpr (merge sym leaf a ((memE U).mp hx))
  intro x hx y hy e
  exact (forth x ((memE U).mp hx)).symm.trans ((congrArg (outside S) e).trans (forth y ((memE U).mp hy)))

def total (S : SetV V) (l as' : List (SetV V)) :=
  (as'.map fun a => (fiber S a l).length).sum

theorem increment (S M : SetV V) (l as' : List (SetV V)) (nd : as'.Nodup) :
    total S (M::l) as' = total S l as' + if tr S M ∈ as' then 1 else 0 := by
  induction as' with
  | nil => simp [total]
  | cons a as' ih =>
    obtain ⟨n,d⟩ := List.nodup_cons.mp nd
    specialize ih d
    unfold total at *
    simp only [List.map_cons,List.sum_cons,List.mem_cons]
    rw [ih]
    by_cases e : tr S M = a
    · simp [fiber,e,n,Nat.add_assoc,Nat.add_comm,Nat.add_left_comm]
    simp [fiber,e,Nat.add_assoc]

theorem partitionSum (S : SetV V) (l as' : List (SetV V)) (nd : as'.Nodup)
    (cov : ∀ x ∈ l, tr S x ∈ as') : total S l as' = l.length := by
  induction l with
  | nil =>
    clear cov nd
    induction as' with
    | nil => rfl
    | cons a xs ih => simpa [total,fiber] using ih
  | cons x xs ih =>
    rw [increment _ _ _ _ nd,if_pos (cov x (by simp)),ih (fun y hy => cov y (by simp [hy]))]
    rfl

theorem formula (sym : ∀ x y, E x y → E y x) (leaf : leaves E S) :
    m U E allV = ((enum U (ind E S)).map fun a => m U E (remV E S a)).sum := by
  unfold m
  rw [← partitionSum S _ (enum U (ind E S)) (nodupE U _)
    (fun x hx => (memE U).mpr (traceInd ((memE U).mp hx)))]
  unfold total
  exact congrArg List.sum (List.map_congr_left fun a ha => by
    first | rfl | apply equalFiber U sym leaf; simpa using ha)

def bare (E : V → V → Prop) (H : SetV V) := ∀ x y, H x → H y → ¬ E x y
theorem existsM (sym : ∀ x y, E x y → E y x) (loop : ∀ x, ¬ E x x)
    (a : ind E H A) : ∃ B ∈ enum U (mis E H), ∀ x, A x → B x := by
  obtain ⟨B,b,i,d⟩ := extend sym loop U.vertices a
  exact ⟨B,(memE U).mpr ⟨b,fun x => d x (U.full x)⟩,i⟩

def empty : SetV V := fun _ => False
theorem positive (sym : ∀ x y, E x y → E y x) (loop : ∀ x, ¬ E x x) (H : SetV V) :
    0 < m U E H := by
  obtain ⟨B,b,_⟩ := existsM U sym loop (H:=H) (A:=empty) (fun _ h => False.elim h)
  exact List.length_pos_of_mem b

theorem single (sym : ∀ x y, E x y → E y x) (loop : ∀ x, ¬ E x x) :
    m U E H = 1 ↔ bare E H := by
  constructor
  · intro eq x y hx hy e
    have inc : ∀ v, H v → ∃ B ∈ enum U (mis E H), B v := by
      intro v hv
      obtain ⟨B,b,i⟩ := existsM U sym loop (H:=H) (A:=fun z => z=v)
        (by intro z hz; subst z; exact ⟨hv,fun w hw => hw.symm ▸ loop v⟩)
      exact ⟨B,b,i v rfl⟩
    obtain ⟨B,b,i⟩ := inc x hx
    obtain ⟨C,c,j⟩ := inc y hy
    have same : B = C := by
      unfold m at eq
      obtain ⟨w,d⟩ := List.length_eq_one_iff.mp eq
      simp [d] at b c
      exact b.trans c.symm
    exact (((memE U).mp b).1 x i).2 y (same.symm ▸ j) e
  intro h
  have le : m U E H ≤ [H].length := by
    apply injLen id _ _ (nodupE U _)
    · intro B b
      have t := (memE U).mp b
      simp only [List.mem_singleton,id_eq]
      funext x
      apply propext
      refine ⟨fun i => (t.1 x i).1,fun hx => byContradiction fun n => ?_⟩
      obtain ⟨y,j,e⟩ := t.2 x hx n
      exact h x y hx (t.1 y j).1 e
    exact fun _ _ _ _ e => e
  have := positive U sym loop H
  simp at le
  omega

theorem sumPerm {l r : List Nat} (h : l.Perm r) : l.sum = r.sum := by
  induction h with
  | nil => rfl
  | cons a _ ih => simp [ih]
  | swap => simp [Nat.add_left_comm]
  | trans _ _ i j => exact i.trans j

theorem ones (f : SetV V → Nat) (pos : ∀ x, 0 < f x) (l : List (SetV V)) :
    l.length ≤ (l.map f).sum ∧
    ((l.map f).sum = l.length ↔ ∀ x ∈ l, f x = 1) := by
  induction l with
  | nil => simp
  | cons a l ih =>
    simp only [List.length_cons,List.map_cons,List.sum_cons,List.forall_mem_cons,← ih.2]
    have := pos a
    have := ih.1
    constructor <;> omega

def coversEdges (E : V → V → Prop) (S : SetV V) :=
  ∀ s, S s → ∀ x y, ¬ S x → ¬ S y → E x y → E x s ∨ E y s

theorem equality (sym : ∀ x y, E x y → E y x) (loop : ∀ x, ¬ E x x)
    (leaf : leaves E S) :
    let rhs := m U E (fun x => ¬ S x) + (enum U (ind E S)).length - 1
    rhs ≤ m U E allV ∧ (m U E allV = rhs ↔ coversEdges E S) := by
  let l := enum U (ind E S)
  let r := l.erase empty
  let f := fun a => m U E (remV E S a)
  have mem : empty ∈ l := (memE U).mpr (fun _ h => False.elim h)
  have p : l.Perm (empty :: r) := List.perm_cons_erase mem
  have len : l.length = r.length+1 := p.length_eq
  have base : remV E S empty = (fun x => ¬ S x) := by
    funext x
    simp [remV,empty]
  have eq : m U E allV = m U E (fun x => ¬ S x) + (r.map f).sum := by
    rw [formula U sym leaf]
    change (l.map f).sum = _
    rw [sumPerm (p.map f),List.map_cons,List.sum_cons]
    have e : f empty = m U E (fun x => ¬ S x) := by unfold f; rw [base]
    rw [e]
  have h := ones f (fun a => positive U sym loop _) r
  have key : (∀ a ∈ r, f a = 1) ↔ coversEdges E S := by
    constructor
    · intro good s hs x y hx hy edge
      let a : SetV V := fun z => z=s
      have ne : a ≠ empty := fun e => show empty s from e ▸ (show a s from rfl)
      have j : a ∈ r := (List.mem_erase_of_ne ne).mpr ((memE U).mpr
        (by intro z hz; change z=s at hz; subst z; exact ⟨hs,fun w hw => hw.symm ▸ loop s⟩))
      have b := (single U sym loop (H:=remV E S a)).mp (good a j)
      by_cases e : E x s
      · exact .inl e
      right
      apply byContradiction
      intro n
      exact b x y ⟨hx,fun w hw => hw.symm ▸ e⟩ ⟨hy,fun w hw => hw.symm ▸ n⟩ edge
    intro cover a ha
    have ne : a ≠ empty := fun e => (nodupE U (ind E S)).not_mem_erase (e ▸ ha)
    have ex : ∃ s, a s := by
      apply byContradiction
      intro n
      exact ne (funext fun s => propext ⟨fun t => n ⟨s,t⟩,fun h => False.elim h⟩)
    obtain ⟨s,hs⟩ := ex
    have sub : ind E S a := (memE U).mp (List.mem_of_mem_erase ha)
    apply (single U sym loop).mpr
    intro x y hx hy e
    exact (cover s (sub s hs).1 x y hx.1 hy.1 e).elim (hx.2 s hs) (hy.2 s hs)
  change m U E _ + l.length - 1 ≤ _ ∧ (_ = m U E _ + l.length - 1 ↔ _)
  rw [← key,← h.2,eq,len]
  have := h.1
  first | rfl | omega | constructor <;> omega

-- The usual support set in a connected simple graph of order at least three.
def supports (E : V → V → Prop) : SetV V :=
  fun s => ∃ l, E s l ∧ ∀ y, E l y → y = s

theorem supportLeaves (E : V → V → Prop)
    (connected : ∀ P : SetV V, (∃ x, P x) → (∀ x y, P x → E x y → P y) → ∀ x, P x)
    (third : ∀ a b : V, ∃ z, z ≠ a ∧ z ≠ b) : leaves E (supports E) := by
  intro s h
  obtain ⟨l,e,u⟩ := h
  refine ⟨l,?_,e,u⟩
  rintro ⟨t,f,w⟩
  have eq := u t f
  subst t
  obtain ⟨z,a,b⟩ := third s l
  refine (connected (fun x => x=s ∨ x=l) ⟨s,.inl rfl⟩ ?_ z).elim a b
  intro x y hx g
  rcases hx with rfl|rfl
  · exact .inr (w y g)
  exact .inl (u y g)

#print axioms supportLeaves
#print axioms formula
#print axioms equality
end
end Fibers
