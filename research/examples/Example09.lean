theorem pnpChecked (w : List Bool) : (fun (xs : List Bool) (s : Nat) => let q := xs.foldl (fun q b => if q == 0 then (if b then 1 else 0) else (if q == 1 then (if b then 0 else 1) else (0))) s; (q == 0)) w 0 = (fun (xs : List Bool) (s : Nat) => let q := xs.foldl (fun q b => if q == 0 then (if b then 1 else 0) else (if q == 1 then (if b then 0 else 2) else (if q == 2 then (if b then 0 else 1) else (0)))) s; (q == 0)) w 0 := by
  let l := fun (xs : List Bool) (s : Nat) => let q := xs.foldl (fun q b => if q == 0 then (if b then 1 else 0) else (if q == 1 then (if b then 0 else 1) else (0))) s; (q == 0)
  let r := fun (xs : List Bool) (s : Nat) => let q := xs.foldl (fun q b => if q == 0 then (if b then 1 else 0) else (if q == 1 then (if b then 0 else 2) else (if q == 2 then (if b then 0 else 1) else (0)))) s; (q == 0)
  have invariant (xs : List Bool) : l xs 0 = r xs 0 ∧ l xs 1 = r xs 1 ∧ l xs 1 = r xs 2 := by
    induction xs with
    | nil => exact ⟨rfl, rfl, rfl⟩
    | cons b xs ih =>
      rcases ih with ⟨h0, h1, h2⟩
      cases b
      · exact ⟨h0, h2, h1⟩
      · exact ⟨h1, h0, h0⟩
  exact (invariant w).1
#print axioms pnpChecked
