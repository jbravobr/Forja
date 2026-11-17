import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Stream;

/**
 * Run as {@code java PitMaven.java <pit jars> <classes> <threads> <mutators> <excluded methods>
 * <maven> <maven arguments...>} in the directory of a project Maven builds. Has Maven compile the
 * project and write the classpath of its tests, then starts PIT's command line with the jars the
 * Forja installed. Nothing of the project changes: PIT is not a dependency of it, and the report
 * and the lists go to .forja-mutation, in a directory whoever runs this has made a copy of.
 */
public final class PitMaven {
    private static final String OUT = ".forja-mutation";
    private static final String DEPENDENCY =
            "org.apache.maven.plugins:maven-dependency-plugin:3.8.1";
    private static final String MAIN = "org.pitest.mutationtest.commandline.MutationCoverageReport";
    private static final Pattern ENGINE = Pattern.compile("junit-platform-engine-(.+)\\.jar");

    public static void main(String[] args) throws Exception {
        Path jars = Path.of(args[0]).toAbsolutePath();
        String classes = args[1];
        String threads = args[2];
        String mutators = args[3];
        String excluded = args[4];
        List<String> maven = List.of(args).subList(5, args.length);
        Path out = Path.of(OUT).toAbsolutePath();
        Files.createDirectories(out);
        Path report = out.resolve("mutations.xml");
        Files.deleteIfExists(report);  // the report is the one of this run or none

        Path resolved = out.resolve("dependencies.txt");
        int code = run(with(maven, "test-compile", DEPENDENCY + ":build-classpath",
                "-Dmdep.outputFile=" + resolved, "-Dmdep.includeScope=test"));
        if (code != 0) {
            System.exit(code);
        }
        List<Path> tested = new ArrayList<>();
        tested.add(Path.of("target", "test-classes").toAbsolutePath());
        tested.add(Path.of("target", "classes").toAbsolutePath());
        for (String entry : Files.readString(resolved).strip().split(File.pathSeparator)) {
            if (!entry.isBlank()) {
                tested.add(Path.of(entry));
            }
        }
        // The plugin for JUnit 5 only beside the JUnit Platform, and with the launcher of the
        // platform the project resolves: Maven leaves the launcher to Surefire, so it is not
        // among the dependencies of the tests.
        Path engine = named(tested, "junit-platform-engine-");
        if (engine != null && named(tested, "junit-platform-launcher-") == null) {
            Path launcher = launcherBeside(engine);
            if (launcher == null) {
                System.err.println("forja: " + engine.getFileName() + " is not in a Maven repository");
                System.exit(2);
            }
            if (!Files.isRegularFile(launcher)) {
                String version = launcher.getParent().getFileName().toString();
                run(with(maven, DEPENDENCY + ":get",
                        "-Dartifact=org.junit.platform:junit-platform-launcher:" + version));
            }
            if (!Files.isRegularFile(launcher)) {
                System.err.println("forja: the launcher of the JUnit Platform was not found: " + launcher);
                System.exit(2);
            }
            tested.add(launcher);
        }
        // in a file, one in each line: a classpath does not fit a command line
        Path list = out.resolve("classpath.txt");
        Files.write(list, tested.stream().map(Path::toString).toList(), StandardCharsets.UTF_8);

        List<String> own = new ArrayList<>();
        try (Stream<Path> files = Files.list(jars)) {
            for (Path jar : files.sorted().toList()) {
                String name = jar.getFileName().toString();
                boolean plugin = name.startsWith("pitest-junit5-plugin-");
                if (name.endsWith(".jar") && (engine != null || !plugin)) {
                    own.add(jar.toString());
                }
            }
        }
        // each class and the ones written inside it
        List<String> targets = new ArrayList<>();
        for (String name : classes.split(",")) {
            targets.add(name);
            targets.add(name + "$*");
        }
        List<String> pit = new ArrayList<>(List.of(
                Path.of(System.getProperty("java.home"), "bin", "java").toString(),
                "-cp", String.join(File.pathSeparator, own), MAIN,
                "--reportDir", out.toString(),
                "--targetClasses", String.join(",", targets),
                "--sourceDirs", Path.of("src", "main", "java").toAbsolutePath().toString(),
                "--classPathFile", list.toString(),
                "--includeLaunchClasspath=false",
                "--mutableCodePaths", tested.get(1).toString(),
                "--outputFormats", "XML",
                "--timestampedReports=false",
                "--failWhenNoMutations=false",
                "--mutators", mutators,
                "--excludedMethods", excluded,
                "--threads", threads));
        // the tests, by what is at the top of the folder of the test classes. A lone * would be
        // turned by the java.exe of Windows into the files of the directory it runs in
        List<String> tests = topOf(tested.get(0));
        if (!tests.isEmpty()) {
            pit.add("--targetTests");
            pit.add(String.join(",", tests));
        }
        code = run(pit);
        // When PIT finds no mutant to make it ends well and writes no report at all (it leaves
        // before its listeners start): a report that is missing then is one with no mutant in it.
        if (code == 0 && !Files.exists(report)) {
            Files.writeString(report, "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<mutations>\n</mutations>\n");
        }
        System.exit(code);
    }

    private static List<String> with(List<String> command, String... more) {
        List<String> whole = new ArrayList<>(command);
        whole.addAll(List.of(more));
        return whole;
    }

    private static int run(List<String> command) throws IOException, InterruptedException {
        return new ProcessBuilder(command).inheritIO().start().waitFor();
    }

    private static Path named(List<Path> paths, String start) {
        for (Path path : paths) {
            if (path.getFileName().toString().startsWith(start)) {
                return path;
            }
        }
        return null;
    }

    /** Where the launcher of the same version is, in the repository the engine came from. */
    private static Path launcherBeside(Path engine) {
        Matcher found = ENGINE.matcher(engine.getFileName().toString());
        Path artifact = engine.getParent() == null ? null : engine.getParent().getParent();
        if (!found.matches() || artifact == null || artifact.getParent() == null) {
            return null;
        }
        String version = found.group(1);
        return artifact.resolveSibling("junit-platform-launcher").resolve(version)
                .resolve("junit-platform-launcher-" + version + ".jar");
    }

    private static List<String> topOf(Path classes) throws IOException {
        List<String> found = new ArrayList<>();
        if (!Files.isDirectory(classes)) {
            return found;
        }
        try (Stream<Path> entries = Files.list(classes)) {
            for (Path entry : entries.sorted().toList()) {
                String name = entry.getFileName().toString();
                if (Files.isDirectory(entry)) {
                    found.add(name + ".*");
                } else if (name.endsWith(".class")) {
                    found.add(name.substring(0, name.length() - ".class".length()) + "*");
                }
            }
        }
        return found;
    }
}
