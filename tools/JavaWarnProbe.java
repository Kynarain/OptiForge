import kynarain.cn.optiforge.JarGuide;
public final class JavaWarnProbe {
    public static void main(String[] args) {
        StringBuilder notes = new StringBuilder();
        boolean odd = JarGuide.check(notes, "jdk17", "26.3", 17);
        System.out.println("odd=" + odd);
        System.out.print(notes);
    }
}