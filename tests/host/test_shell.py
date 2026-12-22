# SPDX-License-Identifier: MIT
# Host test of examples/shell/shell.py: every built-in, the shell's language (quotes, \,
# wildcards, ~, |, >, >>) and the programs, through shell.run_line(), in a temporary
# directory (shell_harness.py). Runs on the unix port:
#   cd tests/host && micropython test_shell.py
# TMPDIR, if set, is where the temporary directory goes (else /tmp).
import os
import re
import sys

from shell_harness import check, exists, read, run, setup, teardown, write
import shell_harness as h

shell = h.shell


def like(got, pattern):
    """One line of output that matches pattern (MicroPython's re knows no \\n)."""
    assert got.endswith("\n") and got.count("\n") == 1, got
    m = re.match(pattern + "$", got[:-1])
    assert m, "%r does not match %r" % (got, pattern)
    return m


BLUE, RESET = shell.BLUE, shell.RESET
tmp = setup()
skipped = []
try:
    # ---- Files and directories ----
    write("a.txt", "one\ntwo\nthree\n")
    write("b.txt", "Alpha\nbeta\nGamma\n")
    write("c.py", "x = 1\n")
    check("mkdir sub", "")
    assert exists(tmp + "/sub")
    check("mkdir sub", "mkdir: File exists\n")
    check("mkdir", "mkdir: missing operand\n")
    check("mkdir -p deep/er/est", "")
    assert exists(tmp + "/deep/er/est")
    check("mkdir -p deep/er", "")  # already there: no error with -p
    check("mkdir -x d", "mkdir: invalid option -- 'x'\n")

    check("pwd", tmp + "\n")
    check("ls", "a.txt  b.txt  c.py  %sdeep%s  %ssub%s\n" % (BLUE, RESET, BLUE, RESET))
    check("ls sub", "")
    check("ls -1 sub deep", "sub:\n\ndeep:\n%ser%s\n" % (BLUE, RESET))
    check("ls -F | cat", "a.txt\nb.txt\nc.py\ndeep/\nsub/\n")  # no colour in a pipe
    write(".hidden", "")
    check("ls -a sub", "")
    assert ".hidden" in run("ls -a") and ".hidden" not in run("ls")
    got = run("ls -l a.txt")
    like(got, r"-rw-r--r--       14 \d\d\d\d-\d\d-\d\d \d\d:\d\d a.txt")
    got = run("ls -lh deep")
    assert got.endswith(" %ser%s\n" % (BLUE, RESET)), got
    like(got.replace(BLUE, "").replace(RESET, ""), r"drwxr-xr-x        0 [-\d]+ [:\d]+ er")
    check("ls nothing", "ls: No such file or directory\n")

    check("cd sub", "")
    check("pwd", tmp + "/sub\n")
    check("cd ..", "")
    check("cd a b", "cd: too many arguments\n")
    check("cd nothing", "cd: No such file or directory\n")
    check("cd", "")  # no argument: "/"
    check("pwd", "/\n")
    check("cd " + tmp, "")

    check("touch new.txt", "")
    assert read("new.txt") == ""
    check("touch a.txt", "")
    assert read("a.txt") == "one\ntwo\nthree\n", "touch changed a file"
    check("touch", "touch: missing file operand\n")

    got = run("stat a.txt")
    assert got.startswith("  File: %s/a.txt\n  Size: 14  regular file\n" % tmp), got
    like(got.split("\n", 2)[2], r"Modify: [-\d]+ [:\d]+")
    got = run("stat sub")
    assert got.startswith("  File: %s/sub\n  Type: directory\n" % tmp), got
    check("stat", "stat: missing operand\n")

    check("cp a.txt sub", "")
    assert read("sub/a.txt") == read("a.txt")
    check("cp a.txt copy.txt", "")
    assert read("copy.txt") == read("a.txt")
    check("cp a.txt b.txt sub", "")
    assert read("sub/b.txt") == read("b.txt")
    check("cp a.txt b.txt copy.txt", "cp: Not a directory\n")
    check("cp a.txt", "cp: missing destination file operand\n")
    check("cp a.txt a.txt", "cp: '%s/a.txt' and '%s/a.txt' are the same file\n" % (tmp, tmp))
    check("cp sub sub2", "cp: -r not specified; omitting directory '%s/sub'\n" % tmp)
    check("cp -r sub sub2", "")
    assert read("sub2/a.txt") == read("a.txt") and read("sub2/b.txt") == read("b.txt")
    check("cp -r sub sub/inner", "cp: cannot copy '%s/sub' into itself\n" % tmp)

    check("mv copy.txt moved.txt", "")
    assert not exists("copy.txt") and read("moved.txt") == read("a.txt")
    check("mv moved.txt sub", "")
    assert exists("sub/moved.txt") and not exists("moved.txt")
    check("mv nothing x", "mv: No such file or directory\n")
    check("mv sub2 sub3", "")
    assert exists("sub3/a.txt") and not exists("sub2")

    check("rmdir sub3", "rmdir: Directory not empty\n")
    check("rmdir", "rmdir: missing operand\n")
    check("rm", "rm: missing operand\n")
    check("rm -f", "")
    check("rm -f nothing", "")
    check("rm nothing", "rm: No such file or directory\n")
    check("rm sub3", "rm: Is a directory\n")
    check("rm sub3/a.txt sub3/b.txt", "")
    check("rmdir sub3", "")
    assert not exists("sub3")
    check("rm -r deep", "")
    assert not exists("deep")
    check("mkdir -p deep/er", "")
    check("rm -R deep", "")
    assert not exists("deep")
    check("rm -rf /", "rm: refusing to remove /\n")

    check("mkdir t", "")
    write("t/x.py", "")
    check("mkdir t/u", "")
    write("t/u/y.txt", "abc")
    check("tree t", "t\n|-- u\n|   `-- y.txt\n`-- x.py\n")
    check("cd t", "")
    check("tree", ".\n|-- u\n|   `-- y.txt\n`-- x.py\n")
    check("cd ..", "")

    check("find t", "t\nt/u\nt/u/y.txt\nt/x.py\n")
    check("find t -name '*.py'", "t/x.py\n")
    check('find t -name "*.txt"', "t/u/y.txt\n")
    check("find t -name *.py", "")  # expanded here first, to c.py, as in any shell
    check("find nothing", "find: No such file or directory\n")

    check("du t", "3\tt\n")
    write("t/big", b"x" * 3000)
    check("du -h t", "2K\tt\n")
    check("du -s t sub", "3003\tt\n45\tsub\n")

    # ---- Text ----
    check("cat a.txt", "one\ntwo\nthree\n")
    check("cat a.txt c.py", "one\ntwo\nthree\nx = 1\n")
    check("cat -n a.txt", "     1  one\n     2  two\n     3  three\n")
    check("cat", "cat: missing file operand\n")
    check("cat nothing", "cat: No such file or directory\n")
    check("cat sub", "cat: Is a directory\n")

    write("n.txt", "".join("%d\n" % i for i in range(1, 16)))
    check("head n.txt", "".join("%d\n" % i for i in range(1, 11)))
    check("head -n 2 n.txt", "1\n2\n")
    check("head -3 n.txt", "1\n2\n3\n")
    check("head -n x n.txt", "head: invalid number: x\n")
    check("head -1 a.txt b.txt", "==> a.txt <==\none\n==> b.txt <==\nAlpha\n")
    check("tail n.txt", "".join("%d\n" % i for i in range(6, 16)))
    check("tail -2 n.txt", "14\n15\n")
    check("tail -n 1 a.txt b.txt", "==> a.txt <==\nthree\n==> b.txt <==\nGamma\n")

    check("wc a.txt", "      3       3      14 a.txt\n")
    check("wc -l a.txt", "      3 a.txt\n")
    check("wc -wc a.txt", "      3      14 a.txt\n")
    check("wc -l a.txt b.txt", "      3 a.txt\n      3 b.txt\n      6 total\n")

    check("grep t a.txt", "two\nthree\n")
    check("grep -v t a.txt", "one\n")
    check("grep -n t a.txt", "2:two\n3:three\n")
    check("grep -c t a.txt", "2\n")
    check("grep a b.txt", "Alpha\nbeta\nGamma\n")
    check("grep -i alpha b.txt", "Alpha\n")
    check("grep -in GAMMA b.txt", "3:Gamma\n")
    check("grep e a.txt b.txt", "a.txt:one\na.txt:three\nb.txt:beta\n")
    check("grep -c e a.txt b.txt", "a.txt:2\nb.txt:1\n")
    check("grep", "grep: usage: grep [-invc] text [file...]\n")

    check("sort b.txt", "Alpha\nGamma\nbeta\n")
    check("sort -r a.txt", "two\nthree\none\n")

    write("ab.bin", b"AB\x00\xff")
    check("hexdump ab.bin", "00000000  41 42 00 ff%s  |AB..|\n" % (" " * 36))
    write("long.bin", b"0123456789abcdefXY")
    check("hd long.bin", "00000000  30 31 32 33 34 35 36 37 38 39 61 62 63 64 65 66  |0123456789abcdef|\n"
          "00000010  58 59%s  |XY|\n" % (" " * 42))

    check("echo", "\n")
    check("echo hello  world", "hello world\n")
    check("echo -n hi", "hi")

    # ---- The shell's language ----
    check('echo "a  b" \'c  d\'', "a  b c  d\n")
    check('echo "say \\"hi\\""', 'say "hi"\n')
    check("echo a\\ b", "a b\n")
    check("echo *.txt", "a.txt b.txt n.txt new.txt\n")
    check("echo ?.txt", "a.txt b.txt n.txt\n")
    check("echo '*.txt'", "*.txt\n")
    check("echo z*", "z*\n")  # no match: the word stays
    check("echo t/*.py", "t/x.py\n")
    check("echo .h*", ".hidden\n")
    check("echo ~ ~/x", "/ /x\n")
    check("echo '~'", "~\n")
    check('echo "abc', "syntax error: unterminated quote\n")
    check("| cat", "syntax error near '|'\n")
    check("echo >", "syntax error near '>'\n")
    check("echo a > | cat", "syntax error near '>'\n")
    check(">x", "syntax error: command expected\n")
    check("", "")
    check("   ", "")
    check("nothing here", "nothing: command not found\n")

    check("cat a.txt | grep t", "two\nthree\n")
    check("cat a.txt|grep t|wc -l", "      2\n")
    check("cat b.txt | sort | head -1", "Alpha\n")
    check("echo hi | cat -n", "     1  hi\n")
    check("echo x | nothing | cat", "nothing: command not found\n")  # the pipeline stops
    check("echo hi > out.txt", "")
    assert read("out.txt") == "hi\n"
    check("echo there >> out.txt", "")
    assert read("out.txt") == "hi\nthere\n"
    check("echo new >out.txt", "")
    assert read("out.txt") == "new\n"
    check("cat a.txt | grep o > out.txt", "")
    assert read("out.txt") == "one\ntwo\n"
    check("echo x > nothing/f", "echo: No such file or directory\n")
    check("ls > ls.txt", "")
    assert read("ls.txt").startswith("a.txt\nab.bin\nb.txt\n"), read("ls.txt")

    # ---- System ----
    check("df", "Mounted on         Size        Used       Avail  Use%\n"
          "/                409600      307200      102400   75%\n")
    check("df -h", "Mounted on         Size        Used       Avail  Use%\n"
          "/                  400K        300K        100K   75%\n")
    got = run("free")
    m = like(got, r"Python heap: total (\d+)  used (\d+)  free (\d+)")
    assert m and int(m.group(1)) == int(m.group(2)) + int(m.group(3)), got
    check("uname", "mpy-host\n")
    check("uname -a", "mpy-host host 1.29.0 test build host with the unix port\n")
    got = run("date")
    like(got, r"\d\d\d\d-\d\d-\d\d \d\d:\d\d:\d\d")
    got = run("uptime")
    like(got, r"up \d+:\d\d:\d\d")
    check("sleep 0.01", "")
    check("sleep", "sleep: missing operand\n")
    check("sleep x", "sleep: invalid syntax for number\n")
    shell.history[:] = ["ls", "pwd"]
    check("history", "    1  ls\n    2  pwd\n")
    shell.history[:] = []
    check("clear", "\x1b[2J\x1b[H")
    check("cls", "\x1b[2J\x1b[H")
    got = run("help")
    assert got.startswith("Files:  ls [-lahF1]") and got.endswith("~ is /\n"), got
    check("reboot", "")
    assert h.machine.resets == 1
    try:
        shell.run_line("exit")
        raise AssertionError("exit did not leave")
    except shell.Exit:
        pass

    # ---- Programs ----
    check("mkdir bin", "")
    write("bin/hello.py", "import sys\nprint('hello', sys.argv[1:], __name__)\n")
    write("args.py", "import sys\nprint(sys.argv)\n")
    write("bin/quit.py", "import sys\nprint('before')\nsys.exit()\nprint('after')\n")
    check("hello a 'b c'", "hello ['a', 'b c'] __main__\n")
    check("args.py x", "['%s/args.py', 'x']\n" % tmp)
    check("./args.py", "['%s/args.py']\n" % tmp)
    check("python args.py y", "['%s/args.py', 'y']\n" % tmp)
    check("python", "python: usage: python file.py|file.mpy [arguments] (Ctrl-C stops it)\n")
    check("python nothing.py", "python: No such file or directory\n")
    check("python nothing.mpy", "python: No such file or directory\n")
    check("quit", "before\n")
    argv = sys.argv[:]
    check("hello", "hello [] __main__\n")
    assert sys.argv == argv, "sys.argv not given back"
    check("which ls hello nothing", "ls: shell built-in\n%s/bin/hello.py\nnothing not found\n" % tmp)
    # Today a program's print() reaches the terminal, not the pipe or the file (step 0.4
    # of the utilities plan changes this).
    check("hello > out.txt", "hello [] __main__\n")
    assert read("out.txt") == ""
    check("hello | wc -l", "hello [] __main__\n      0\n")
    assert "hello" in shell.programs() and "quit" in shell.programs()

    # ---- Compiled programs (.mpy, step 0.3): cli(args) ----
    mpy_cross = os.getenv("MPY_CROSS")
    if not mpy_cross:
        skipped.append(".mpy programs: set MPY_CROSS to an mpy-cross of the same MicroPython")
    else:
        def compile_to(name, source):
            """name.mpy alone, as an installed program is: no .py beside it."""
            write("src.py", source)
            assert os.system("%s -o %s.mpy src.py" % (mpy_cross, name)) == 0, "mpy-cross failed"
            os.remove("src.py")

        compile_to("bin/greet", "import sys\nprint_at_import = 1\n\ndef cli(args):\n"
                   "    print('greet', args, sys.argv[1:], __name__)\n")
        path_before, modules_before = sys.path[:], set(sys.modules)
        check("greet a 'b c'", "greet ['a', 'b c'] ['a', 'b c'] greet\n")  # its print goes to the screen
        assert sys.path == path_before and set(sys.modules) == modules_before, "left in sys.path or sys.modules"
        check("which greet", "%s/bin/greet.mpy\n" % tmp)
        assert shell.programs().count("greet") == 1
        check("python bin/greet.mpy x", "greet ['x'] ['x'] greet\n")
        # both in one folder: the .py, as import would take it
        compile_to("bin/both", "def cli(args):\n    print('the .mpy')\n")
        write("bin/both.py", "print('the .py')\n")
        check("which both", "%s/bin/both.py\n" % tmp)
        check("both", "the .py\n")
        sentinel = object()
        sys.modules["greet"] = sentinel  # a module of the same name, imported by someone else
        check("greet", "greet [] [] greet\n")
        assert sys.modules["greet"] is sentinel, "the other module was not put back"
        del sys.modules["greet"]
        # no cli(): it runs at its import
        compile_to("bin/plain", "open('ran.txt', 'w').write('yes')\n")
        check("plain", "")
        assert read("ran.txt") == "yes"
        # an error inside cli(): the shell goes on, sys.argv and sys.path as before
        compile_to("bin/broken", "def cli(args):\n    raise ValueError('inside')\n")
        argv = sys.argv[:]
        print("(a traceback of ValueError: inside is expected here)")
        run("broken x")  # the traceback goes to sys.stdout, as for a .py
        assert sys.argv == argv and sys.path == path_before and "broken" not in sys.modules
        check("echo still here", "still here\n")
        check("greet > out.txt", "greet [] [] greet\n")  # as for a .py: not caught by >
finally:
    teardown()

assert not h.exists(tmp), "temporary directory left behind"
for what in skipped:
    print("SKIPPED:", what)
print("test_shell: OK")
