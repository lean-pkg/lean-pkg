import Fx.Statements
import Fx.Heads

/-! The claims' declarations (the decl part of the probe reads these). -/
namespace Paper

theorem main (hA : Hyp.A) (hB : Hyp.B) : Hyp.C := by
  intro n
  rw [hA n, hB n]

theorem implicitA {hA : Hyp.A} (hB : Hyp.B) : Hyp.C := main hA hB

theorem param (n : Nat) (h : Hyp.PA n) : Hyp.PA n := h

theorem useAx (_h : Heads.Ax) : True := trivial
theorem useOp (_h : Heads.Op) : True := trivial
theorem useInd (_h : Heads.Ind) : True := trivial

/-- A named input after a leading `∃` (LO field report): no outer binder, so only nested-hyp shows it. -/
theorem nestedExists : ∃ C : Nat, ∀ t : Nat, Hyp.PA t → t + C = t := ⟨0, fun _ h => h⟩
/-- One inside the right side of an `∧`. -/
theorem nestedAnd : True ∧ (Hyp.D → True) := ⟨trivial, fun _ => trivial⟩

end Paper
