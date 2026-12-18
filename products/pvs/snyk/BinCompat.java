import org.springframework.asm.*;

import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;

/**
 * Usage: java BinCompat cp-before.txt cp-after.txt
 * Scans every class of every jar that is identical in both classpaths (the "consumers"),
 * collects their class/method/field references, and reports references that resolve
 * on the old classpath but not on the new one. Also counts references into changed jars.
 */
public class BinCompat {
    record CI(String sup, String[] itf, Set<String> methods, Set<String> fields, String jar) {}

    static Map<String, CI> index(List<String> jars) throws IOException {
        Map<String, CI> m = new HashMap<>();
        for (String j : jars) {
            if (!j.endsWith(".jar")) continue;
            try (ZipFile z = new ZipFile(j)) {
                for (Enumeration<? extends ZipEntry> e = z.entries(); e.hasMoreElements(); ) {
                    ZipEntry ze = e.nextElement();
                    String n = ze.getName();
                    if (!n.endsWith(".class") || n.startsWith("META-INF/") || n.endsWith("module-info.class")) continue;
                    try (InputStream in = z.getInputStream(ze)) {
                        CI ci = read(in.readAllBytes(), j);
                        if (ci != null) m.putIfAbsent(n.substring(0, n.length() - 6), ci);
                    } catch (Exception ignore) { }
                }
            }
        }
        return m;
    }

    static CI read(byte[] b, String jar) {
        ClassReader cr = new ClassReader(b);
        Set<String> ms = new HashSet<>(), fs = new HashSet<>();
        String[] sup = new String[1];
        String[][] itf = new String[1][];
        cr.accept(new ClassVisitor(Opcodes.ASM9) {
            public void visit(int v, int a, String name, String sig, String s, String[] i) { sup[0] = s; itf[0] = i; }
            public MethodVisitor visitMethod(int a, String n, String d, String s, String[] e) { ms.add(n + d); return null; }
            public FieldVisitor visitField(int a, String n, String d, String s, Object v) { fs.add(n); return null; }
        }, ClassReader.SKIP_CODE | ClassReader.SKIP_DEBUG | ClassReader.SKIP_FRAMES);
        return new CI(sup[0], itf[0] == null ? new String[0] : itf[0], ms, fs, jar);
    }

    static final Map<String, Optional<CI>> jdk = new HashMap<>();

    static CI find(Map<String, CI> idx, String n) {
        CI c = idx.get(n);
        if (c != null) return c;
        return jdk.computeIfAbsent(n, k -> {
            try (InputStream in = ClassLoader.getPlatformClassLoader().getResourceAsStream(k + ".class")) {
                return in == null ? Optional.empty() : Optional.of(read(in.readAllBytes(), "JDK"));
            } catch (IOException e) { return Optional.empty(); }
        }).orElse(null);
    }

    static boolean hasMember(Map<String, CI> idx, String owner, String key, boolean field, Set<String> seen) {
        if (owner == null || !seen.add(owner)) return false;
        CI c = find(idx, owner);
        if (c == null) return false;
        if (field ? c.fields.contains(key) : c.methods.contains(key)) return true;
        if (!field && (owner.equals("java/lang/invoke/MethodHandle") || owner.equals("java/lang/invoke/VarHandle"))) {
            String n = key.substring(0, key.indexOf('('));
            for (String m : c.methods) if (m.startsWith(n + "(")) return true;
        }
        if (hasMember(idx, c.sup, key, field, seen)) return true;
        for (String i : c.itf) if (hasMember(idx, i, key, field, seen)) return true;
        return false;
    }

    static String check(Map<String, CI> idx, String ref) {
        String[] p = ref.split(" ", 3);
        String owner = p[1];
        while (owner.startsWith("[")) owner = owner.substring(1);
        if (owner.startsWith("L") && owner.endsWith(";")) owner = owner.substring(1, owner.length() - 1);
        if (owner.length() == 1) return null;
        if (find(idx, owner) == null) return "missing class " + owner;
        if (p[0].equals("C")) return null;
        if (p[1].startsWith("[")) return null;
        boolean field = p[0].equals("F");
        return hasMember(idx, owner, p[2], field, new HashSet<>()) ? null : "missing " + (field ? "field " : "method ") + owner + "." + p[2];
    }

    public static void main(String[] a) throws Exception {
        List<String> before = Files.readAllLines(Path.of(a[0])), after = Files.readAllLines(Path.of(a[1]));
        Set<String> unchanged = new LinkedHashSet<>(before);
        unchanged.retainAll(new HashSet<>(after));
        Set<String> changedAfter = new HashSet<>(after);
        changedAfter.removeAll(unchanged);
        Map<String, CI> ib = index(before), ia = index(after);
        Set<String> changedClasses = new HashSet<>();
        for (var e : ia.entrySet()) if (changedAfter.contains(e.getValue().jar)) changedClasses.add(e.getKey());
        for (var e : ib.entrySet()) if (!unchanged.contains(e.getValue().jar)) changedClasses.add(e.getKey());

        Map<String, Integer> refsIntoChanged = new TreeMap<>();
        List<String> regressions = new ArrayList<>();
        int controlBreaks = 0;
        for (String j : unchanged) {
            if (!j.endsWith(".jar")) continue;
            try (ZipFile z = new ZipFile(j)) {
                for (Enumeration<? extends ZipEntry> e = z.entries(); e.hasMoreElements(); ) {
                    ZipEntry ze = e.nextElement();
                    String n = ze.getName();
                    if (!n.endsWith(".class") || n.startsWith("META-INF/") || n.endsWith("module-info.class")) continue;
                    Set<String> refs = new HashSet<>();
                    try (InputStream in = z.getInputStream(ze)) {
                        collect(in.readAllBytes(), refs);
                    } catch (Exception ex) { continue; }
                    String cls = n.substring(0, n.length() - 6);
                    for (String r : refs) {
                        String owner = r.split(" ", 3)[1];
                        if (!changedClasses.contains(owner)) continue;
                        refsIntoChanged.merge(Path.of(j).getFileName().toString(), 1, Integer::sum);
                        String pb = check(ib, r), pa = check(ia, r);
                        if (pb == null && pa != null) regressions.add(Path.of(j).getFileName() + " " + cls + " -> " + pa);
                        if (pb != null && pa == null) controlBreaks++;
                    }
                }
            }
        }
        System.out.println("unchanged jars: " + unchanged.size() + ", changed jars (after): " + changedAfter.size());
        System.out.println("refs from unchanged jars into changed classes: " + refsIntoChanged.values().stream().mapToInt(i -> i).sum()
                + " from " + refsIntoChanged.size() + " jars");
        refsIntoChanged.forEach((k, v) -> System.out.println("  " + v + "\t" + k));
        System.out.println("refs that resolved before but not after (regressions): " + regressions.size());
        regressions.stream().sorted().forEach(r -> System.out.println("  " + r));
        System.out.println("refs that failed before but resolve after: " + controlBreaks);
    }

    static void collect(byte[] b, Set<String> refs) {
        new ClassReader(b).accept(new ClassVisitor(Opcodes.ASM9) {
            public void visit(int v, int a, String name, String sig, String s, String[] i) {
                if (s != null) refs.add("C " + s + " -");
                if (i != null) for (String x : i) refs.add("C " + x + " -");
            }
            public MethodVisitor visitMethod(int a, String n, String d, String s, String[] e) {
                return new MethodVisitor(Opcodes.ASM9) {
                    public void visitMethodInsn(int op, String o, String mn, String md, boolean itf) { refs.add("M " + o + " " + mn + md); }
                    public void visitFieldInsn(int op, String o, String fn, String fd) { refs.add("F " + o + " " + fn); }
                    public void visitTypeInsn(int op, String t) { refs.add("C " + t + " -"); }
                };
            }
        }, ClassReader.SKIP_DEBUG | ClassReader.SKIP_FRAMES);
    }
}
