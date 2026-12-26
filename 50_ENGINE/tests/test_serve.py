"""`terrane serve`: the settings it reads, what it refuses, and what it hands
the app's server.

The server itself is never started: the loaded module is replaced by one
whose `main` records what it was given. The remote is the bare repository of
`test_team.py`, in the test's own scratch folder.
"""

from __future__ import annotations

import contextlib
import io
import os
import socket
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE.parent))

from test_team import _Remote, git  # noqa: E402
from terrane import cli  # noqa: E402

VARIABLES = ("TERRANE_REPOSITORY", "TERRANE_BASE", "TERRANE_WORKING", "TERRANE_USER_HEADER",
             "TERRANE_ALLOW_HOST", "TERRANE_HOST", "TERRANE_PORT", "TERRANE_INTO")
#: An address with a token as its user's name, which is let through, so it
#: has to be kept out of what is printed. Nothing is asked of the host.
SECRET = "https://s3cr3t@host.invalid/team/estate.git"


class _Serve(_Remote):
    def setUp(self) -> None:
        super().setUp()
        env = mock.patch.dict(os.environ)  # puts every variable back afterward
        env.start()
        self.addCleanup(env.stop)
        for name in VARIABLES:
            os.environ.pop(name, None)
        #: What the replaced server's `main` was called with, a call each.
        self.served: list = []
        fake = types.SimpleNamespace(main=self._main)
        loaded = mock.patch.object(cli, "_app_server", return_value=fake)
        loaded.start()
        self.addCleanup(loaded.stop)
        self.into = self.tmp / "server"

    def _main(self, argv: list) -> int:
        self.served.append(list(argv))
        return 0

    def serve(self, *args: str) -> tuple:
        """(exit code, standard output, standard error)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(["serve", *args])
        return code, out.getvalue(), err.getvalue()

    def given(self, *more: str) -> list:
        """The settings a run needs, and `more`."""
        return ["--repository", str(self.remote), "--user-header", "X-User", "--into", str(self.into), *more]

    def after(self, option: str) -> str:
        argv = self.served[0]
        return argv[argv.index(option) + 1]


class TestSettings(_Serve):
    def refused(self, code_out_err: tuple, option: str, variable: str) -> None:
        code, out, err = code_out_err
        self.assertEqual(code, 2, err)
        self.assertIn(option, err)
        self.assertIn(variable, err)
        self.assertEqual(out, "")
        self.assertEqual(self.served, [])
        self.assertFalse(self.into.exists(), "nothing is cloned for a setting that is refused")

    def test_the_repository_is_required(self) -> None:
        self.refused(self.serve("--user-header", "X-User", "--into", str(self.into)),
                     "--repository", "TERRANE_REPOSITORY")

    def test_the_user_header_is_required(self) -> None:
        self.refused(self.serve("--repository", str(self.remote), "--into", str(self.into)),
                     "--user-header", "TERRANE_USER_HEADER")

    def test_a_blank_option_is_refused(self) -> None:
        for option, variable in (("--repository", "TERRANE_REPOSITORY"), ("--base", "TERRANE_BASE"),
                                 ("--working", "TERRANE_WORKING"), ("--user-header", "TERRANE_USER_HEADER"),
                                 ("--allow-host", "TERRANE_ALLOW_HOST"), ("--host", "TERRANE_HOST"),
                                 ("--port", "TERRANE_PORT"), ("--into", "TERRANE_INTO")):
            with self.subTest(option=option):
                self.refused(self.serve(*self.given(option, "  ")), option, variable)

    def test_a_blank_variable_is_refused(self) -> None:
        for variable in VARIABLES:
            option = "--" + variable.replace("TERRANE_", "").lower().replace("_", "-")
            args = ["--repository", str(self.remote), "--user-header", "X-User", "--into", str(self.into)]
            if option in args:
                del args[args.index(option):args.index(option) + 2]
            with self.subTest(variable=variable), mock.patch.dict(os.environ, {variable: " "}):
                self.refused(self.serve(*args), option, variable)

    def test_a_port_that_is_not_one_is_refused(self) -> None:
        for port in ("eighty", "80.5", "0", "65536", "-1"):
            with self.subTest(port=port):
                self.refused(self.serve(*self.given("--port=" + port)), "--port", "TERRANE_PORT")
            with self.subTest(variable=port), mock.patch.dict(os.environ, {"TERRANE_PORT": port}):
                self.refused(self.serve(*self.given()), "--port", "TERRANE_PORT")

    def test_the_working_branch_cannot_be_the_base_branch(self) -> None:
        for args in (("--base", "main", "--working", "main"), ("--working", "main"),
                     ("--base", "terrane/working")):
            with self.subTest(args=args):
                code, out, err = self.serve(*self.given(*args))
                self.assertEqual(code, 2, err)
                self.assertIn("--working", err)
                self.assertIn("--base", err)
                self.assertFalse(self.into.exists())
                self.assertEqual(self.served, [])


    def test_the_estate_it_serves_is_not_named_by_root(self) -> None:
        """Taken and not used, it looked as if that folder was being served."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(["--root", str(self.tmp), "serve", *self.given()])
        self.assertEqual((code, out.getvalue(), self.served), (2, "", []))
        self.assertIn("--root", err.getvalue())
        self.assertIn("--repository", err.getvalue())
        self.assertFalse(self.into.exists())


class TestAPasswordInTheAddress(_Serve):
    def test_it_is_refused_before_anything_is_made(self) -> None:
        for address in ("https://somebody:s3cr3t@host.invalid/team/estate.git",
                        "https://:s3cr3t@host.invalid/team/estate.git",
                        "ssh://somebody:s3cr3t@host.invalid/team/estate.git",
                        "https://somebody:s3cr3t/more@host.invalid/team/estate.git",
                        # The password's own characters end the authority early,
                        # at a port that is empty or a number.
                        "https://somebody:/s3cr3t@host.invalid/team/estate.git",
                        "https://somebody:12/s3cr3t@host.invalid/team/estate.git",
                        "https://somebody:12?s3cr3t@host.invalid/team/estate.git",
                        "https://somebody:12#s3cr3t@host.invalid/team/estate.git",
                        "https://somebody@example.org:12/s3cr3t@host.invalid/team/estate.git"):
            for given in ("option", "variable"):
                args = ["--user-header", "X-User"]
                env = {}
                if given == "option":
                    args += ["--repository", address]
                else:
                    env["TERRANE_REPOSITORY"] = address
                with self.subTest(address=address, given=given), mock.patch.dict(os.environ, env), \
                        mock.patch.object(tempfile, "mkdtemp", side_effect=AssertionError("made")), \
                        mock.patch.object(cli.team_module, "clone", side_effect=AssertionError("cloned")):
                    code, out, err = self.serve(*args)
                    self.assertEqual((code, out), (2, ""), err)
                    self.assertIn("--repository", err)
                    self.assertIn("TERRANE_REPOSITORY", err)
                    self.assertIn("credential helper", err)
                    for part in ("s3cr3t", "somebody", "host.invalid", "estate.git"):
                        self.assertNotIn(part, err)
                    self.assertEqual(self.served, [])

    def test_a_user_alone_and_the_ssh_forms_are_let_through(self) -> None:
        for address in ("https://org@dev.azure.com/org/project/_git/repo",
                        "https://host.invalid:8443/team/estate.git", "git@host.invalid:team/estate.git",
                        "ssh://git@host.invalid/team/estate.git"):
            with self.subTest(address=address), \
                    mock.patch.object(cli.team_module, "clone", return_value=self.into) as cloned:
                code, _, err = self.serve("--repository", address, "--user-header", "X-User",
                                          "--into", str(self.into))
                self.assertEqual((code, err), (0, ""))
                self.assertEqual(cloned.call_args[0][0].url, address)


class TestServe(_Serve):
    def test_the_server_is_given_the_clone_pinned_and_for_a_team(self) -> None:
        code, out, err = self.serve(*self.given("--allow-host", "one.example", "--allow-host", "two.example"))
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(len(self.served), 1)
        argv = self.served[0]
        self.assertIn("--pinned", argv)
        self.assertEqual(self.after("--root"), str(self.into))
        self.assertEqual(self.after("--user-header"), "X-User")
        self.assertEqual(self.after("--team-base"), "main")
        self.assertEqual(self.after("--team-working"), "terrane/working")
        self.assertEqual(self.after("--host"), "0.0.0.0")
        self.assertEqual(self.after("--port"), "8020")
        self.assertEqual([argv[at + 1] for at, word in enumerate(argv) if word == "--allow-host"],
                         ["one.example", "two.example"])
        self.assertEqual(git("rev-parse", "--abbrev-ref", "HEAD", cwd=self.into), "terrane/working")
        self.assertIn("main", out)
        self.assertIn("terrane/working", out)
        self.assertIn("8020", out)
        self.assertNotIn(str(self.remote), out)
        self.assertNotIn("remote.git", out)

    def test_the_environment_is_read(self) -> None:
        git("branch", "approved", "main", cwd=self.remote)
        os.environ.update({"TERRANE_REPOSITORY": str(self.remote), "TERRANE_BASE": "approved",
                           "TERRANE_WORKING": "drafts", "TERRANE_USER_HEADER": "X-From-Proxy",
                           "TERRANE_ALLOW_HOST": "one.example, two.example,", "TERRANE_HOST": "127.0.0.1",
                           "TERRANE_PORT": "9100", "TERRANE_INTO": str(self.into)})
        code, _, err = self.serve()
        self.assertEqual((code, err), (0, ""))
        argv = self.served[0]
        self.assertEqual(self.after("--root"), str(self.into))
        self.assertEqual(self.after("--team-base"), "approved")
        self.assertEqual(self.after("--team-working"), "drafts")
        self.assertEqual(self.after("--user-header"), "X-From-Proxy")
        self.assertEqual(self.after("--host"), "127.0.0.1")
        self.assertEqual(self.after("--port"), "9100")
        self.assertEqual([argv[at + 1] for at, word in enumerate(argv) if word == "--allow-host"],
                         ["one.example", "two.example"])

    def test_an_option_wins_over_its_variable(self) -> None:
        os.environ.update({name: "from-the-variable" for name in VARIABLES})
        os.environ["TERRANE_PORT"] = "not a number"
        code, _, err = self.serve(*self.given("--base", "main", "--working", "mine", "--host", "127.0.0.1",
                                              "--port", "9200", "--allow-host", "one.example"))
        self.assertEqual((code, err), (0, ""))
        self.assertNotIn("from-the-variable", self.served[0])
        self.assertEqual(self.after("--port"), "9200")
        self.assertEqual(self.after("--root"), str(self.into))

    def test_without_into_the_clone_goes_to_a_folder_of_its_own(self) -> None:
        # The temporary folder is moved inside the test's own, so what is made
        # goes with it and nothing has to be worked out to remove it.
        with mock.patch.object(tempfile, "tempdir", str(self.tmp)):
            code, _, err = self.serve("--repository", str(self.remote), "--user-header", "X-User")
        self.assertEqual((code, err), (0, ""))
        root = Path(self.after("--root"))
        self.assertEqual(root.parent, self.tmp)
        self.assertTrue(root.name.startswith("terrane-serve-"), root.name)
        self.assertTrue((root / "10_MODEL" / "model.yaml").is_file(), "the clone is left in place")

    def test_the_servers_exit_code_is_the_commands(self) -> None:
        self._main = lambda argv: 7
        cli._app_server.return_value = types.SimpleNamespace(main=self._main)
        self.assertEqual(self.serve(*self.given())[0], 7)

    def test_a_token_in_the_address_is_printed_nowhere(self) -> None:
        with mock.patch.object(cli.team_module, "clone", return_value=self.into) as cloned:
            code, out, err = self.serve("--repository", SECRET, "--user-header", "X-User", "--into", str(self.into))
        self.assertEqual(code, 0, err)
        self.assertEqual(cloned.call_args[0][0].url, SECRET)
        for said in (out, err, " ".join(self.served[0])):
            for part in ("s3cr3t", "host.invalid", "estate.git"):
                self.assertNotIn(part, said)


class TestNotStarted(_Serve):
    def failed(self, ran: tuple) -> str:
        code, out, err = ran
        self.assertEqual(code, 1, err)
        self.assertEqual(out, "")
        self.assertEqual(self.served, [])
        return err

    def test_a_repository_that_cannot_be_cloned(self) -> None:
        with socket.socket() as closed:
            closed.bind(("127.0.0.1", 0))
            port = closed.getsockname()[1]
        address = "https://s3cr3t@127.0.0.1:%d/team/estate.git" % port
        err = self.failed(self.serve("--repository", address, "--user-header", "X-User", "--into", str(self.into)))
        self.assertIn("git clone failed", err)
        for part in ("s3cr3t", "team/estate.git", "Traceback"):
            self.assertNotIn(part, err)

    def test_a_repository_without_the_base_branch(self) -> None:
        err = self.failed(self.serve(*self.given("--base", "approved")))
        self.assertIn("the repository has no branch approved", err)

    def test_a_repository_that_holds_no_estate(self) -> None:
        bare = self._bare("empty.git", {"notes.txt": "nothing modeled\n"})
        err = self.failed(self.serve("--repository", str(bare), "--user-header", "X-User", "--into", str(self.into)))
        self.assertIn("the estate is not at the top of the repository", err)
        self.assertNotIn("empty.git", err)

    def test_a_folder_with_something_in_it(self) -> None:
        self.into.mkdir()
        (self.into / "mine.txt").write_text("mine\n", encoding="utf-8")
        err = self.failed(self.serve(*self.given()))
        self.assertIn("is already there and not empty", err)
        self.assertEqual((self.into / "mine.txt").read_text(encoding="utf-8"), "mine\n")


class TestHelp(unittest.TestCase):
    def test_the_help_says_how_to_sign_in(self) -> None:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
            cli.main(["serve", "--help"])
        said = " ".join(out.getvalue().split())
        self.assertIn("credential helper", said)
        self.assertIn("no password or token", said)
        self.assertIn("is refused", said)


if __name__ == "__main__":
    unittest.main()
