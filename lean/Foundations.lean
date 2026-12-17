namespace ProjectPNP

theorem doubleNegation (a : Bool) : (!(!a)) = a := by
  cases a <;> rfl
#print axioms doubleNegation

theorem resolutionSound (p a b : Prop) (h : p ∨ a) (k : ¬p ∨ b) : a ∨ b := by
  exact h.elim (fun hp => k.elim (fun hn => False.elim (hn hp)) Or.inr) Or.inl
#print axioms resolutionSound

end ProjectPNP
