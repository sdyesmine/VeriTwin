// Pilote C# de VeriTwin (même rôle que child_runner.py pour Python).
// Usage : dotnet pilote.dll <type complet> <méthode> <nombre de paramètres>   (cas en JSON sur l'entrée standard)
// Les valeurs JSON sont converties vers les vrais types des paramètres (int, double, string, int[], List<int>...).
// Réponse : une ligne « __VERITWIN__{json} ».
using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;

public static class VeriTwinPilote
{
    public static int Main(string[] a)
    {
        var demande = JsonDocument.Parse(Console.In.ReadToEnd()).RootElement;
        MethodInfo m;
        object instance = null;
        try
        {
            var type = Assembly.GetExecutingAssembly().GetType(a[0], true);
            int n = int.Parse(a[2]);
            const BindingFlags tout = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Instance | BindingFlags.DeclaredOnly;
            m = type.GetMethods(tout).FirstOrDefault(x => x.Name == a[1] && x.GetParameters().Length == n)
                ?? throw new MissingMethodException($"{a[1]} avec {n} paramètre(s)");
            if (m.ContainsGenericParameters) throw new NotSupportedException("méthode générique");
            if (!m.IsStatic) instance = Activator.CreateInstance(type, true);
        }
        catch (Exception e)
        {
            return Repondre(new JsonObject { ["erreur_chargement"] = $"{e.GetType().Name}: {e.Message}" });
        }
        var resultats = new JsonArray();
        var options = new JsonSerializerOptions { PropertyNameCaseInsensitive = true, IncludeFields = true };
        foreach (var cas in demande.GetProperty("cas").EnumerateArray())
        {
            var ps = m.GetParameters();
            object[] args;
            try
            {
                var vals = cas.EnumerateArray().ToArray();
                args = ps.Select((p, i) => Convertir(vals[i], p.ParameterType, options)).ToArray();
            }
            catch (Exception e)   // entrée impossible à convertir vers le type du paramètre
            {
                resultats.Add(new JsonObject { ["exception"] = "TypeError", ["message"] = Court(e.Message) });
                continue;
            }
            try
            {
                var r = m.Invoke(instance, args);
                if (r is System.Threading.Tasks.Task t)
                {
                    t.GetAwaiter().GetResult();
                    var res = t.GetType().GetProperty("Result");
                    r = res != null && res.PropertyType.Name != "VoidTaskResult" ? res.GetValue(t) : null;
                }
                resultats.Add(new JsonObject { ["valeur"] = Ecrire(r, 0) });
            }
            catch (Exception e)
            {
                var x = e is TargetInvocationException && e.InnerException != null ? e.InnerException : e;
                resultats.Add(new JsonObject { ["exception"] = x.GetType().Name, ["message"] = Court(x.Message) });
            }
        }
        return Repondre(new JsonObject { ["resultats"] = resultats });
    }

    static int Repondre(JsonNode n)
    {
        Console.Out.Flush();
        Console.WriteLine();
        Console.WriteLine("__VERITWIN__" + n.ToJsonString());
        Console.Out.Flush();
        Environment.Exit(0);
        return 0;
    }

    static string Court(string s) => s == null ? "" : s.Length > 120 ? s[..120] : s;

    static object Convertir(JsonElement v, Type t, JsonSerializerOptions o)
    {
        if (v.ValueKind == JsonValueKind.Null)
        {
            if (t.IsValueType && Nullable.GetUnderlyingType(t) == null) throw new ArgumentException($"null pour {t.Name}");
            return null;
        }
        if (t == typeof(char) || t == typeof(char?))
        {
            var s = v.GetString();
            if (s == null || s.Length != 1) throw new ArgumentException("un caractère attendu");
            return s[0];
        }
        if (t == typeof(object)) return JsonSerializer.Deserialize<object>(v.GetRawText(), o);
        // JSON strict : un texte n'est pas converti en nombre, un nombre à virgule n'entre pas dans un int
        return v.Deserialize(t, o);
    }

    static JsonNode Ecrire(object r, int prof)
    {
        if (r == null || prof > 50) return null;
        switch (r)
        {
            case bool b: return JsonValue.Create(b);
            case string s: return JsonValue.Create(s);
            case char c: return JsonValue.Create(c.ToString());
            case double d: return Flottant(d);
            case float f: return Flottant(f);
            case decimal m: return JsonNode.Parse(m.ToString(CultureInfo.InvariantCulture));
            case sbyte or byte or short or ushort or int or uint or long or ulong:
                return JsonNode.Parse(Convert.ToString(r, CultureInfo.InvariantCulture));
            case Enum e: return JsonValue.Create(e.ToString());
            case DateTime dt: return JsonValue.Create(dt.ToString("o"));
            case IDictionary dico:
            {
                var o = new JsonObject();
                foreach (DictionaryEntry x in dico) o[Convert.ToString(x.Key, CultureInfo.InvariantCulture)] = Ecrire(x.Value, prof + 1);
                return o;
            }
            case IEnumerable liste:
            {
                var tab = new JsonArray();
                foreach (var x in liste) tab.Add(Ecrire(x, prof + 1));
                return tab;
            }
        }
        var t = r.GetType();
        if (t.FullName != null && t.FullName.StartsWith("System.ValueTuple"))
            return new JsonArray(t.GetFields().Select(f => Ecrire(f.GetValue(r), prof + 1)).ToArray());
        var objet = new JsonObject();
        foreach (var p in t.GetProperties(BindingFlags.Public | BindingFlags.Instance).Where(p => p.GetIndexParameters().Length == 0))
            objet[p.Name] = Ecrire(p.GetValue(r), prof + 1);
        foreach (var f in t.GetFields(BindingFlags.Public | BindingFlags.Instance))
            objet[f.Name] = Ecrire(f.GetValue(r), prof + 1);
        return objet.Count > 0 ? objet : JsonValue.Create(r.ToString());
    }

    static JsonNode Flottant(double d)
    {
        if (double.IsNaN(d)) return JsonValue.Create("nan");
        if (double.IsInfinity(d)) return JsonValue.Create(d > 0 ? "inf" : "-inf");
        return JsonValue.Create(Math.Round(d, 9));
    }
}
