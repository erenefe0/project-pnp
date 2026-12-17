theorem pnpChecked (a b : Bool) : (((!a) && b) ^^ ((a ^^ b) ^^ b)) = ((a ^^ b) || b) := by
  cases a <;> cases b <;> rfl
#print axioms pnpChecked
