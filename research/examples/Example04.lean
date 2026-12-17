theorem pnpChecked (a b c : Bool) : (a || ((a ^^ b) && (b || c))) = (a || b) := by
  cases a <;> cases b <;> cases c <;> rfl
#print axioms pnpChecked
