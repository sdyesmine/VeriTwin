/**
 * Mention obtenue pour une note sur 20.
 * R1. Si note < 0 ou note > 20, lever RangeError.
 * R2. note < 10 : "Ajourné".
 * R3. 10 <= note < 12 : "Passable".
 * R4. 12 <= note < 14 : "Assez bien".
 * R5. 14 <= note < 16 : "Bien".
 * R6. note >= 16 : "Très bien".
 */
export function mention(note: number): string {
  if (note < 0 || note > 20) throw new RangeError("note hors limites");
  if (note < 10) return "Ajourné";
  if (note <= 12) return "Passable";
  if (note < 14) return "Assez bien";
  if (note < 16) return "Bien";
  return "Très bien";
}
