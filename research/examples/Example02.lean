theorem pnpChecked (f : Bool → Bool) (a b c : Bool) : (f ((!a) ^^ (!b))) = (((f (a ^^ b)) ^^ c) ^^ c) := by
  suffices aux : ∀ x y : Bool, f false = x → f true = y → (f ((!a) ^^ (!b))) = (((f (a ^^ b)) ^^ c) ^^ c) by
    exact aux _ _ rfl rfl
  intro x y hx hy
  have hf (z : Bool) : f z = (if z then y else x) := by cases z <;> first | exact hx | exact hy
  simp only [hf]
  all_goals cases a <;> cases b <;> cases c <;> cases x <;> cases y <;> rfl
#print axioms pnpChecked
