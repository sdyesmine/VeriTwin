namespace Demo.Age;

public static class Categories
{
    /// <summary>
    /// Catégorie tarifaire selon l'âge.
    /// R1. Si age est négatif, lever ArgumentException.
    /// R2. age inférieur à 13 : "enfant".
    /// R3. de 13 à 17 ans : "adolescent".
    /// R4. de 18 à 64 ans : "adulte".
    /// R5. 65 ans ou plus : "senior".
    /// </summary>
    public static string Categorie(int age)
    {
        if (age < 0) throw new ArgumentException("âge négatif");
        if (age < Seuils.Adolescent) return "enfant";
        if (age < Seuils.Adulte) return "adolescent";
        if (age < Seuils.Senior - 1) return "adulte";
        return "senior";
    }
}
