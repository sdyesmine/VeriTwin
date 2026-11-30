// Pilote Java de VeriTwin (même rôle que child_runner.py pour Python).
// Usage : java -cp ... Pilote <classe complète> <méthode> <nombre de paramètres>   (cas en JSON sur l'entrée standard)
// Les valeurs JSON sont converties vers les vrais types des paramètres (int, double, String, int[], List<Integer>...).
// Réponse : une ligne « __VERITWIN__{json} ».
import java.lang.reflect.*;
import java.math.BigDecimal;
import java.math.BigInteger;
import java.nio.charset.StandardCharsets;
import java.util.*;

public class Pilote {
    public static void main(String[] a) throws Exception {
        String entree = new String(System.in.readAllBytes(), StandardCharsets.UTF_8);
        Map<?, ?> demande = (Map<?, ?>) new Lecteur(entree).valeur();
        Method m;
        Object instance = null;
        try {
            Class<?> c = Class.forName(a[0]);
            int n = Integer.parseInt(a[2]);
            m = null;
            for (Method x : c.getDeclaredMethods())
                if (x.getName().equals(a[1]) && x.getParameterCount() == n) { m = x; break; }
            if (m == null) throw new NoSuchMethodException(a[1] + " avec " + n + " paramètre(s)");
            m.setAccessible(true);
            if (!Modifier.isStatic(m.getModifiers())) {
                Constructor<?> k = c.getDeclaredConstructor();
                k.setAccessible(true);
                instance = k.newInstance();
            }
        } catch (Throwable e) {
            repondre("{\"erreur_chargement\":" + texte(e.getClass().getSimpleName() + ": " + e.getMessage()) + "}");
            return;
        }
        StringBuilder sb = new StringBuilder("{\"resultats\":[");
        boolean premier = true;
        for (Object cas : (List<?>) demande.get("cas")) {
            if (!premier) sb.append(',');
            premier = false;
            List<?> args = (List<?>) cas;
            try {
                Type[] types = m.getGenericParameterTypes();
                Object[] v = new Object[types.length];
                for (int i = 0; i < types.length; i++) v[i] = convertir(args.get(i), types[i]);
                Object r = m.invoke(instance, v);
                sb.append("{\"valeur\":").append(ecrire(r, 0)).append('}');
            } catch (InvocationTargetException e) {
                Throwable t = e.getCause();
                sb.append("{\"exception\":").append(texte(t.getClass().getSimpleName()))
                  .append(",\"message\":").append(texte(court(t.getMessage()))).append('}');
            } catch (Throwable e) {   // entrée impossible à convertir vers le type du paramètre
                sb.append("{\"exception\":\"TypeError\",\"message\":").append(texte(court(e.toString()))).append('}');
            }
        }
        repondre(sb.append("]}").toString());
    }

    static void repondre(String json) {
        System.out.flush();
        System.out.println();
        System.out.println("__VERITWIN__" + json);
        System.out.flush();
        System.exit(0);
    }

    static String court(String s) { return s == null ? "" : s.length() > 120 ? s.substring(0, 120) : s; }

    // ------------------------------------------------------------ JSON -> type Java
    static Object convertir(Object v, Type t) {
        Class<?> c = t instanceof Class ? (Class<?>) t : t instanceof ParameterizedType ? (Class<?>) ((ParameterizedType) t).getRawType() : Object.class;
        if (v == null) {
            if (c.isPrimitive()) throw new IllegalArgumentException("null pour un type primitif " + c.getName());
            return null;
        }
        if (c == int.class || c == Integer.class) return entier(v).intValue();
        if (c == long.class || c == Long.class) return entier(v).longValue();
        if (c == short.class || c == Short.class) return entier(v).shortValue();
        if (c == byte.class || c == Byte.class) return entier(v).byteValue();
        if (c == double.class || c == Double.class) return nombre(v).doubleValue();
        if (c == float.class || c == Float.class) return nombre(v).floatValue();
        if (c == boolean.class || c == Boolean.class) {
            if (!(v instanceof Boolean)) throw new IllegalArgumentException("booléen attendu");
            return v;
        }
        if (c == char.class || c == Character.class) {
            if (!(v instanceof String) || ((String) v).length() != 1) throw new IllegalArgumentException("un caractère attendu");
            return ((String) v).charAt(0);
        }
        if (c == String.class || c == CharSequence.class) {
            if (!(v instanceof String)) throw new IllegalArgumentException("texte attendu");
            return v;
        }
        if (c == BigDecimal.class) return new BigDecimal(v.toString());
        if (c == BigInteger.class) return new BigInteger(entier(v).toString());
        if (c.isEnum()) {
            for (Object e : c.getEnumConstants()) if (((Enum<?>) e).name().equals(v)) return e;
            throw new IllegalArgumentException("valeur inconnue pour " + c.getSimpleName());
        }
        if (c.isArray()) {
            List<?> l = liste(v);
            Object tab = Array.newInstance(c.getComponentType(), l.size());
            for (int i = 0; i < l.size(); i++) Array.set(tab, i, convertir(l.get(i), c.getComponentType()));
            return tab;
        }
        Type[] params = t instanceof ParameterizedType ? ((ParameterizedType) t).getActualTypeArguments() : new Type[0];
        if (Collection.class.isAssignableFrom(c)) {
            Type e = params.length > 0 ? params[0] : Object.class;
            Collection<Object> col = Set.class.isAssignableFrom(c) ? new LinkedHashSet<>() : new ArrayList<>();
            for (Object x : liste(v)) col.add(convertir(x, e));
            return col;
        }
        if (Map.class.isAssignableFrom(c)) {
            if (!(v instanceof Map)) throw new IllegalArgumentException("objet attendu");
            Type tv = params.length > 1 ? params[1] : Object.class;
            Map<Object, Object> m = new LinkedHashMap<>();
            for (Map.Entry<?, ?> x : ((Map<?, ?>) v).entrySet()) m.put(x.getKey(), convertir(x.getValue(), tv));
            return m;
        }
        if (c == Object.class || c.isInstance(v)) return v;
        throw new IllegalArgumentException("type non pris en charge : " + c.getSimpleName());
    }

    static List<?> liste(Object v) {
        if (!(v instanceof List)) throw new IllegalArgumentException("liste attendue");
        return (List<?>) v;
    }

    static BigDecimal nombre(Object v) {
        if (!(v instanceof BigDecimal)) throw new IllegalArgumentException("nombre attendu");
        return (BigDecimal) v;
    }

    static BigInteger entier(Object v) {
        BigDecimal d = nombre(v);
        if (d.stripTrailingZeros().scale() > 0) throw new IllegalArgumentException("entier attendu");
        return d.toBigInteger();
    }

    // ------------------------------------------------------------ résultat Java -> JSON
    static String ecrire(Object r, int prof) {
        if (r == null || prof > 50) return "null";
        if (r instanceof Boolean) return r.toString();
        if (r instanceof Double || r instanceof Float) {
            double d = ((Number) r).doubleValue();
            if (Double.isNaN(d)) return "\"nan\"";
            if (Double.isInfinite(d)) return d > 0 ? "\"inf\"" : "\"-inf\"";
            return new BigDecimal(d).setScale(9, java.math.RoundingMode.HALF_EVEN).stripTrailingZeros().toPlainString();
        }
        if (r instanceof BigDecimal) return ((BigDecimal) r).stripTrailingZeros().toPlainString();
        if (r instanceof Number) return r.toString();
        if (r instanceof Character || r instanceof CharSequence) return texte(r.toString());
        if (r instanceof Enum) return texte(((Enum<?>) r).name());
        if (r.getClass().isArray()) {
            StringBuilder sb = new StringBuilder("[");
            for (int i = 0; i < Array.getLength(r); i++) sb.append(i > 0 ? "," : "").append(ecrire(Array.get(r, i), prof + 1));
            return sb.append(']').toString();
        }
        if (r instanceof Iterable) {
            StringBuilder sb = new StringBuilder("[");
            boolean p = true;
            for (Object x : (Iterable<?>) r) { sb.append(p ? "" : ",").append(ecrire(x, prof + 1)); p = false; }
            return sb.append(']').toString();
        }
        if (r instanceof Map) {
            StringBuilder sb = new StringBuilder("{");
            boolean p = true;
            for (Map.Entry<?, ?> x : ((Map<?, ?>) r).entrySet()) {
                sb.append(p ? "" : ",").append(texte(String.valueOf(x.getKey()))).append(':').append(ecrire(x.getValue(), prof + 1));
                p = false;
            }
            return sb.append('}').toString();
        }
        if (r instanceof Optional) return ((Optional<?>) r).map(x -> ecrire(x, prof + 1)).orElse("null");
        if (r.getClass().isRecord()) {
            StringBuilder sb = new StringBuilder("{");
            boolean p = true;
            for (RecordComponent rc : r.getClass().getRecordComponents()) {
                try {
                    Method acc = rc.getAccessor();
                    acc.setAccessible(true);
                    sb.append(p ? "" : ",").append(texte(rc.getName())).append(':').append(ecrire(acc.invoke(r), prof + 1));
                    p = false;
                } catch (Exception ignore) { }
            }
            return sb.append('}').toString();
        }
        return texte(r.toString());
    }

    static String texte(String s) {
        if (s == null) return "null";
        StringBuilder sb = new StringBuilder("\"");
        for (char ch : s.toCharArray()) {
            switch (ch) {
                case '"': sb.append("\\\""); break;
                case '\\': sb.append("\\\\"); break;
                case '\n': sb.append("\\n"); break;
                case '\r': sb.append("\\r"); break;
                case '\t': sb.append("\\t"); break;
                default: if (ch < 0x20) sb.append(String.format("\\u%04x", (int) ch)); else sb.append(ch);
            }
        }
        return sb.append('"').toString();
    }

    // ------------------------------------------------------------ lecteur JSON minimal (nombres -> BigDecimal)
    static class Lecteur {
        final String s;
        int i = 0;
        Lecteur(String s) { this.s = s; }

        void blancs() { while (i < s.length() && Character.isWhitespace(s.charAt(i))) i++; }

        Object valeur() {
            blancs();
            char c = s.charAt(i);
            if (c == '{') {
                i++;
                Map<String, Object> m = new LinkedHashMap<>();
                blancs();
                if (s.charAt(i) == '}') { i++; return m; }
                while (true) {
                    blancs();
                    String k = (String) valeur();
                    blancs(); i++;          // ':'
                    m.put(k, valeur());
                    blancs();
                    if (s.charAt(i++) == '}') return m;
                }
            }
            if (c == '[') {
                i++;
                List<Object> l = new ArrayList<>();
                blancs();
                if (s.charAt(i) == ']') { i++; return l; }
                while (true) {
                    l.add(valeur());
                    blancs();
                    if (s.charAt(i++) == ']') return l;
                }
            }
            if (c == '"') {
                i++;
                StringBuilder sb = new StringBuilder();
                while (true) {
                    char ch = s.charAt(i++);
                    if (ch == '"') return sb.toString();
                    if (ch == '\\') {
                        char e = s.charAt(i++);
                        switch (e) {
                            case 'n': sb.append('\n'); break;
                            case 't': sb.append('\t'); break;
                            case 'r': sb.append('\r'); break;
                            case 'b': sb.append('\b'); break;
                            case 'f': sb.append('\f'); break;
                            case 'u': sb.append((char) Integer.parseInt(s.substring(i, i + 4), 16)); i += 4; break;
                            default: sb.append(e);
                        }
                    } else sb.append(ch);
                }
            }
            if (s.startsWith("true", i)) { i += 4; return Boolean.TRUE; }
            if (s.startsWith("false", i)) { i += 5; return Boolean.FALSE; }
            if (s.startsWith("null", i)) { i += 4; return null; }
            int d = i;
            while (i < s.length() && "+-0123456789.eE".indexOf(s.charAt(i)) >= 0) i++;
            return new BigDecimal(s.substring(d, i));
        }
    }
}
