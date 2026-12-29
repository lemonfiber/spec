"""`first-party-image.yml`'s own steps: which event proves and which publishes, that a push
changing nothing but a pin publishes nothing, and how the manifest's service is run under
its posture."""

from __future__ import annotations

import ast
import base64
import json
import os
import pathlib
import subprocess
import unittest

import workflow_steps

TOOLING = pathlib.Path(__file__).resolve().parent.parent
WORKFLOW = TOOLING / ".github/workflows/first-party-image.yml"
IMAGE = "ghcr.io/lemonfiber/door"
DIGEST = "sha256:" + "a" * 64
GIT = (
    "git",
    "-c",
    "user.name=test",
    "-c",
    "user.email=test@invalid",
    "-c",
    "commit.gpgsign=false",
    "-c",
    "core.hooksPath=/dev/null",
)


def step(job: str, named: str) -> str:
    return workflow_steps.step(WORKFLOW, job, named)


def embedded(job: str, named: str) -> str:
    return workflow_steps.embedded(WORKFLOW, job, named)


class Settle(workflow_steps.Scratch):
    """A pull request proves; main publishes `main-<12 hex>`; a train tag publishes itself."""

    def setUp(self):
        super().setUp()
        subprocess.run(["git", "init", "--quiet", "--initial-branch=main"], cwd=self.root, check=True)
        (self.root / "plugin.toml").write_text('schema_version = 1\n[plugin]\nversion = "0.18.0"\n')
        subprocess.run(["git", "add", "--all"], cwd=self.root, check=True)
        subprocess.run([*GIT, "commit", "--quiet", "-m", "c"], cwd=self.root, check=True)
        subprocess.run(["git", "remote", "add", "origin", str(self.root)], cwd=self.root, check=True)
        self.sha = self.head()
        self.before = ""

    def head(self) -> str:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=self.root, capture_output=True, text=True, check=True
        ).stdout.strip()

    def settled(
        self,
        event: str,
        kind: str,
        ref: str,
        name: str,
        repository: str = "LemonFiber/lemonfiber-door",
        pinned_in: str = "",
    ) -> tuple[int, dict]:
        output = self.root / ".output"
        output.unlink(missing_ok=True)
        env = {
            "PATH": os.environ["PATH"],
            "GITHUB_OUTPUT": str(output),
            "GITHUB_EVENT_NAME": event,
            "GITHUB_SHA": self.sha,
            "REPOSITORY": repository,
            "DIRECTORY": ".",
            "PINNED_IN": pinned_in,
            "PINNED": ".pinned",
            "KIND": kind,
            "REF": ref,
            "NAME": name,
            "BEFORE": self.before,
            "TOOLING": str(TOOLING),
            "GITHUB_REPOSITORY": repository,
        }
        done = subprocess.run(
            ["bash", "-c", step("settle", "A pull request proves; main and a train tag publish")],
            cwd=self.root,
            env=env,
            capture_output=True,
            text=True,
        )
        said = dict(line.split("=", 1) for line in output.read_text().splitlines()) if output.exists() else {}
        return done.returncode, said

    def test_a_pull_request_proves_and_publishes_nothing(self):
        code, said = self.settled("pull_request", "branch", "refs/pull/1/merge", "1/merge")
        self.assertEqual((code, said["mode"], said["tag"]), (0, "prove", ""))

    def test_main_publishes_its_commit(self):
        code, said = self.settled("push", "branch", "refs/heads/main", "main")
        self.assertEqual(
            (code, said["mode"], said["tag"], said["image"]), (0, "publish", f"main-{self.sha[:12]}", IMAGE)
        )

    def test_main_publishes_nothing_from_a_push_changing_nothing_but_a_pin(self):
        for path, mode in (
            ("recordings/door/a.json", "none"),
            ("conformance/x@1/a.json", "none"),
            ("Dockerfile", "publish"),
        ):
            with self.subTest(path=path):
                self.before = self.head()
                (self.root / path).parent.mkdir(parents=True, exist_ok=True)
                (self.root / path).write_text(path)
                (self.root / "plugin.toml").write_text((self.root / "plugin.toml").read_text() + "# moved\n")
                subprocess.run(["git", "add", "--", path, "plugin.toml"], cwd=self.root, check=True)
                subprocess.run([*GIT, "commit", "--quiet", "-m", "after"], cwd=self.root, check=True)
                self.sha = self.head()
                code, said = self.settled("push", "branch", "refs/heads/main", "main")
                self.assertEqual((code, said["mode"]), (0, mode))

    def test_no_other_branch_publishes(self):
        self.assertNotEqual(self.settled("push", "branch", "refs/heads/feature", "feature")[0], 0)

    def test_a_train_tag_publishes_at_the_version_the_manifest_declares(self):
        code, said = self.settled("push", "tag", "refs/tags/v0.18.0", "v0.18.0")
        self.assertEqual((code, said["tag"]), (0, "v0.18.0"))
        self.assertNotEqual(self.settled("push", "tag", "refs/tags/v0.19.0", "v0.19.0")[0], 0)
        self.assertNotEqual(self.settled("push", "tag", "refs/tags/v0.18.0-rc1", "v0.18.0-rc1")[0], 0)

    def test_a_train_tag_of_a_part_still_running_what_its_dockerfile_builds_on_publishes_nothing(self):
        digest = "sha256:" + "3a" * 32
        (self.root / "Dockerfile").write_text(f"FROM caddy:2.11.6@{digest}\nUSER 1000:1000\n")
        for image, refused in (("caddy", True), ("ghcr.io/lemonfiber/door", False)):
            with self.subTest(image=image):
                (self.root / "plugin.toml").write_text(
                    f'schema_version = 1\n[plugin]\nid = "door"\nversion = "0.18.0"\n\n'
                    f'[[service]]\nid = "door"\nimage = "{image}"\ndigest = "{digest}"\n'
                )
                code, said = self.settled("push", "tag", "refs/tags/v0.18.0", "v0.18.0")
                self.assertEqual((code != 0, said.get("mode")), (refused, None if refused else "publish"))
        code, said = self.settled("push", "branch", "refs/heads/main", "main")
        self.assertEqual((code, said["mode"]), (0, "publish"))

    def test_the_image_is_named_after_the_repository_in_either_organisation(self):
        (self.root / "plugin.toml").write_text(
            'schema_version = 1\n[plugin]\nid = "door"\nversion = "0.18.0"\n'
        )
        for repository, image in (
            ("LemonFiber/lemonfiber-door", IMAGE),
            ("lemonfiber-plugins/door", "ghcr.io/lemonfiber-plugins/door"),
        ):
            with self.subTest(repository):
                code, said = self.settled("push", "branch", "refs/heads/main", "main", repository)
                self.assertEqual((code, said["image"], said["name"]), (0, image, "door"))
        self.assertNotEqual(self.settled("push", "branch", "refs/heads/main", "main", "lemonfiber/spec")[0], 0)

    def test_an_image_another_plugin_runs_publishes_what_changes_its_inputs_on_main_and_no_tag(self):
        (self.root / ".pinned").mkdir()
        (self.root / ".pinned/plugin.toml").write_text('schema_version = 1\n[plugin]\nid = "caddy"\n')
        (self.root / "Dockerfile").write_text("FROM scratch\nCOPY bin /bin\n")
        subprocess.run(["git", "add", "Dockerfile"], cwd=self.root, check=True)
        subprocess.run([*GIT, "commit", "--quiet", "-m", "image"], cwd=self.root, check=True)
        for path, mode in (
            ("README.md", "none"),
            ("recordings/a.json", "none"),
            ("bin/tool", "publish"),
            ("Dockerfile", "publish"),
        ):
            with self.subTest(path=path):
                self.before = self.head()
                (self.root / path).parent.mkdir(parents=True, exist_ok=True)
                (self.root / path).write_text(f"FROM scratch\n# {path}\n")
                subprocess.run(["git", "add", path], cwd=self.root, check=True)
                subprocess.run([*GIT, "commit", "--quiet", "-m", "after"], cwd=self.root, check=True)
                self.sha = self.head()
                code, said = self.settled(
                    "push", "branch", "refs/heads/main", "main", "lemonfiber/lemonfiber-caddy", "lemonfiber-plugins/caddy"
                )
                self.assertEqual((code, said["mode"], said["image"]), (0, mode, "ghcr.io/lemonfiber/caddy"))
        self.assertNotEqual(
            self.settled(
                "push", "tag", "refs/tags/v0.18.0", "v0.18.0", "lemonfiber/lemonfiber-caddy", "lemonfiber-plugins/caddy"
            )[0],
            0,
        )
        for named in ("caddy", "Lemonfiber-Plugins/caddy", "lemonfiber-plugins/../caddy", "-x/caddy", "a/b/c"):
            with self.subTest(named=named):
                self.assertNotEqual(
                    self.settled("pull_request", "branch", "r", "n", "lemonfiber/lemonfiber-caddy", named)[0], 0
                )

    def test_an_image_name_that_is_not_one_is_refused(self):
        for image in ("Door", "door/../x", "-door"):
            with self.subTest(image=image):
                self.assertNotEqual(self.settled("pull_request", "branch", "r", "n", image)[0], 0)


class Plan(workflow_steps.Scratch):
    """The service running the image is run as the manifest says."""

    def planned(self, manifest: str, files: dict[str, str] | None = None) -> tuple[int, dict, str]:
        (self.root / "plugin.toml").write_text(manifest, encoding="utf-8")
        for path, content in (files or {}).items():
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(content, encoding="utf-8")
        plan = self.root / "run.json"
        env = {
            "PATH": os.environ["PATH"],
            "IMAGE": IMAGE,
            "IMAGE_NAME": "door",
            "MANIFEST": str(self.root),
            "RUN_PLAN": str(plan),
            "CONFIG_COPY": str(self.root / "copy"),
            "MOUNT_TREE": str(self.root / "mounts"),
        }
        done = subprocess.run(
            ["python3", "-I", "-c", embedded("posture", "How the manifest says it runs")],
            env=env,
            capture_output=True,
            text=True,
        )
        return done.returncode, (json.loads(plan.read_text()) if plan.exists() else {}), done.stdout

    SERVICE = f'''schema_version = 1
[[service]]
id = "door"
image = "{IMAGE}"
port = 8096
user_mode = "uid"
config_path = "/etc/caddy"
config_ro = true
tmpfs = ["/data", "/config"]
health = {{ kind = "tcp", timeout_s = 30 }}
'''

    def test_standard_holds_six_capabilities_and_gains_no_privilege(self):
        code, plan, _ = self.planned(self.SERVICE, {"config/door/Caddyfile": ":8096\n"})
        self.assertEqual(code, 0)
        args = plan["args"]
        added = [args[i + 1] for i, one in enumerate(args) if one == "--cap-add"]
        self.assertEqual(added, ["CHOWN", "DAC_OVERRIDE", "FOWNER", "SETGID", "SETUID", "KILL"])
        for flag in ("--cap-drop", "no-new-privileges:true", "--pids-limit"):
            self.assertIn(flag, args)
        self.assertNotIn("--read-only", args)
        self.assertIn(f"{self.root / 'copy'}:/etc/caddy:ro", args)
        self.assertEqual(args.count("--tmpfs"), 2)
        self.assertEqual((plan["health"], plan["port"], plan["timeout"]), ("tcp", 8096, 30))
        self.assertEqual((self.root / "copy/Caddyfile").read_text(), ":8096\n")

    def test_confined_holds_nothing_on_a_read_only_root_as_the_operator(self):
        code, plan, _ = self.planned(self.SERVICE.replace('user_mode = "uid"', 'posture = "confined"'))
        self.assertEqual(code, 0)
        self.assertNotIn("--cap-add", plan["args"])
        self.assertIn("--read-only", plan["args"])
        self.assertIn(f"{os.getuid()}:{os.getgid()}", plan["args"])

    def test_constants_and_settings_are_set_and_another_service_is_not(self):
        manifest = (
            self.SERVICE
            + """
[service.env]
A = "1"
B = { setting = "door:b", default = "two" }
C = { url_of = "media.serve" }
"""
        )
        code, plan, said = self.planned(manifest)
        self.assertEqual(code, 0)
        self.assertIn("A=1", plan["args"])
        self.assertIn("B=two", plan["args"])
        self.assertFalse(any(one.startswith("C=") for one in plan["args"]))
        self.assertIn("C names another service", said)

    def test_the_service_of_the_plugin_id_says_how_until_one_runs_the_image(self):
        manifest = 'schema_version = 1\n[plugin]\nid = "door"\n' + self.SERVICE.split("\n", 1)[1].replace(
            IMAGE, "caddy"
        )
        code, plan, said = self.planned(manifest)
        self.assertEqual(code, 0)
        self.assertIn(f"{self.root / 'copy'}:/etc/caddy:ro", plan["args"])
        self.assertEqual((plan["health"], plan["port"]), ("tcp", 8096))
        self.assertIn("so it is run as service door is", said)

    MOUNTED = '\n[[service.mount]]\nfrom = "Caddyfile"\nto = "/etc/caddy/Caddyfile"\nro = true\n'
    WRITABLE = '\n[[service.mount]]\nfrom = "data"\nto = "/data"\n\n[[service.mount]]\nfrom = "state/config"\nto = "/config"\n'

    def test_a_writable_mount_is_an_empty_directory_of_its_own_mount_tree(self):
        code, plan, _ = self.planned(self.SERVICE + self.WRITABLE, {"config/door/data/kept": "x"})
        self.assertEqual(code, 0)
        tree = self.root / "mounts/door"
        self.assertIn(f"{tree / 'data'}:/data", plan["args"])
        self.assertIn(f"{tree / 'state/config'}:/config", plan["args"])
        self.assertEqual([*(tree / "data").iterdir(), *(tree / "state/config").iterdir()], [])
        self.assertEqual((self.root / "copy/data/kept").read_text(), "x")

    def test_a_read_only_mount_is_of_its_own_mount_tree_and_left_to_the_engine(self):
        code, plan, said = self.planned(self.SERVICE + self.MOUNTED, {"config/door/Caddyfile": ":8080\n"})
        self.assertEqual(code, 0)
        self.assertIn(f"{self.root / 'mounts/door/Caddyfile'}:/etc/caddy/Caddyfile:ro", plan["args"])
        self.assertFalse((self.root / "mounts/door/Caddyfile").exists())
        self.assertIn("the engine makes it an empty directory", said)

    def test_a_source_outside_its_own_tree_or_inside_another_is_refused(self):
        for source in ("../../etc", "/etc", "a/./b", "a//b", "", "${HOME}", "Caddyfile/inner"):
            with self.subTest(source=source):
                manifest = (
                    self.SERVICE
                    + self.MOUNTED
                    + self.MOUNTED.replace('"Caddyfile"', f'"{source}"', 1).replace(
                        "/etc/caddy/Caddyfile", "/elsewhere"
                    )
                )
                code, plan, _ = self.planned(manifest)
                self.assertNotEqual(code, 0)
                self.assertEqual(plan, {})

    def test_a_target_a_mount_may_not_land_at_is_refused(self):
        for target, takes_data in (
            ("/", False),
            ("relative", False),
            ("/a/../b", False),
            ("/data/x", True),
            ("/etc/caddy/Caddyfile", False),
        ):
            with self.subTest(target=target):
                manifest = (
                    self.SERVICE
                    + ("takes_data = true\n" if takes_data else "")
                    + self.MOUNTED
                    + (
                        self.MOUNTED.replace('"Caddyfile"', '"other"', 1).replace(
                            "/etc/caddy/Caddyfile", target
                        )
                    )
                )
                self.assertNotEqual(self.planned(manifest)[0], 0)

    def test_a_target_in_the_data_mount_is_held_only_where_it_takes_data(self):
        self.assertEqual(self.planned(self.SERVICE + self.WRITABLE)[0], 0)
        self.assertNotEqual(self.planned(self.SERVICE + "takes_data = true\n" + self.WRITABLE)[0], 0)

    CERTIFICATE = """
[service.certificate]
key = "tls/key.pem"
certificate = "tls/certificate.pem"
names = ["door", "door.internal"]
"""
    DECLARED = SERVICE + CERTIFICATE

    def subjects(self, path: pathlib.Path) -> str:
        return subprocess.run(
            ["openssl", "x509", "-in", str(path), "-noout", "-ext", "subjectAltName"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout

    def test_a_declared_certificate_is_written_into_the_copy_with_an_owner_only_key(self):
        code, _, said = self.planned(self.DECLARED)
        self.assertEqual(code, 0, said)
        copy = self.root / "copy"
        self.assertIn("DNS:door, DNS:door.internal", self.subjects(copy / "tls/certificate.pem"))
        self.assertEqual((copy / "tls/key.pem").stat().st_mode & 0o777, 0o600)

    def test_a_stream_guard_is_handed_the_certificate_the_core_makes(self):
        guard = self.SERVICE + 'provides = ["stream.guard"]\n'
        self.assertEqual(self.planned(guard)[0], 0)
        copy = self.root / "copy"
        self.assertIn("DNS:localhost", self.subjects(copy / "certificate.pem"))
        self.assertTrue((copy / "key.pem").is_file())

    def test_no_certificate_is_written_where_none_is_declared(self):
        self.assertEqual(self.planned(self.SERVICE)[0], 0)
        self.assertEqual(sorted((self.root / "copy").rglob("*.pem")), [])

    def test_a_certificate_that_is_not_one_lemonfiber_writes_is_refused(self):
        refused = [
            self.DECLARED.replace('key = "tls/key.pem"', 'key = "/etc/key.pem"'),
            self.DECLARED.replace('key = "tls/key.pem"', 'key = "../key.pem"'),
            self.DECLARED.replace('key = "tls/key.pem"', 'key = "tls/certificate.pem"'),
            self.DECLARED.replace('names = ["door", "door.internal"]', "names = []"),
            self.DECLARED.replace('names = ["door", "door.internal"]', 'names = ["Door Name"]'),
            self.SERVICE + 'provides = ["stream.guard"]\n' + self.CERTIFICATE,
        ]
        for manifest in refused:
            with self.subTest(manifest=manifest[-60:]):
                self.assertNotEqual(self.planned(manifest)[0], 0)

    def test_a_starting_file_where_the_certificate_is_written_is_refused(self):
        self.assertNotEqual(self.planned(self.DECLARED, {"config/door/tls/key.pem": "shipped\n"})[0], 0)

    def test_no_service_yet_is_run_under_standard(self):
        code, plan, said = self.planned('schema_version = 1\n[plugin]\nid = "door"\n')
        self.assertEqual(code, 0)
        self.assertIn("--cap-add", plan["args"])
        self.assertEqual(plan["health"], "container")
        self.assertIn("runs ghcr.io/lemonfiber/door yet", said)

    @staticmethod
    def granted(args: list[str]) -> list[str]:
        return [args[i + 1] for i, one in enumerate(args) if one == "--cap-add"]

    @staticmethod
    def passed(args: list[str]) -> list[str]:
        return [args[i + 1] for i, one in enumerate(args) if one == "--device"]

    def test_an_egress_guard_holds_net_admin_and_the_tunnel_device_and_nothing_beside(self):
        code, plan, said = self.planned(self.SERVICE + 'shape = "egress-guard"\n')
        self.assertEqual(code, 0, said)
        self.assertEqual(
            self.granted(plan["args"]),
            ["CHOWN", "DAC_OVERRIDE", "FOWNER", "SETGID", "SETUID", "KILL", "NET_ADMIN"],
        )
        self.assertEqual(self.passed(plan["args"]), ["/dev/net/tun:/dev/net/tun"])
        self.assertNotIn("--group-add", plan["args"])
        self.assertIn("no-new-privileges:true", plan["args"])

    def test_render_passes_its_devices_and_their_group_only_where_the_runner_has_them(self):
        code, plan, said = self.planned(self.SERVICE + 'shape = "render"\n')
        self.assertEqual(code, 0, said)
        self.assertEqual(self.granted(plan["args"]), ["CHOWN", "DAC_OVERRIDE", "FOWNER", "SETGID", "SETUID", "KILL"])
        if pathlib.Path("/dev/dri").exists():
            self.assertEqual(self.passed(plan["args"]), ["/dev/dri:/dev/dri"])
            self.assertIn(str(os.stat("/dev/dri").st_gid), plan["args"])
        else:
            self.assertEqual(self.passed(plan["args"]), [])
            self.assertNotIn("--group-add", plan["args"])
            self.assertIn("so it is passed none", said)

    def test_a_setting_is_given_what_a_recording_gives_it_over_its_default(self):
        manifest = (
            self.SERVICE
            + """
[service.env]
A = { setting = "door:a", default = "", recorded_with = "203.0.113.7:51820" }
B = { setting = "door:b", default = "", recorded_with = "minted" }
C = { setting = "door:c", default = "kept" }
"""
        )
        code, plan, said = self.planned(manifest)
        self.assertEqual(code, 0, said)
        self.assertIn("A=203.0.113.7:51820", plan["args"])
        minted = next(one for one in plan["args"] if one.startswith("B="))[2:]
        self.assertEqual(len(base64.b64decode(minted, validate=True)), 32)
        self.assertNotEqual(minted, self.planned(manifest)[1]["args"][plan["args"].index("B=" + minted)][2:])
        self.assertIn("C=kept", plan["args"])

    def test_an_unknown_shape_a_confined_shape_an_unknown_posture_or_a_check_with_no_port_is_refused(self):
        for manifest in (
            self.SERVICE + 'shape = "host-network"\n',
            self.SERVICE.replace('user_mode = "uid"', 'posture = "confined"') + 'shape = "egress-guard"\n',
            self.SERVICE.replace('user_mode = "uid"', 'posture = "loose"'),
            self.SERVICE.replace("port = 8096\n", ""),
        ):
            with self.subTest(manifest=manifest[-40:]):
                self.assertNotEqual(self.planned(manifest)[0], 0)

    def test_a_starting_file_that_is_a_link_is_refused(self):
        (self.root / "config/door").mkdir(parents=True)
        os.symlink("/etc/passwd", self.root / "config/door/Caddyfile")
        self.assertNotEqual(self.planned(self.SERVICE)[0], 0)


class Address(unittest.TestCase):
    """The address the posture check asks a container's health on, as the engine lists it."""

    def setUp(self):
        tree = ast.parse(embedded("posture", "It starts under its posture and passes its health check"))
        found = next(one for one in tree.body if isinstance(one, ast.FunctionDef) and one.name == "address")
        namespace: dict = {}
        exec(compile(ast.Module(body=[found], type_ignores=[]), "address", "exec"), namespace)
        self.address = namespace["address"]

    def test_the_address_the_network_it_is_on_lists_is_taken_where_none_is_listed_beside_them(self):
        container = {"NetworkSettings": {"Networks": {"bridge": {"IPAddress": "172.17.0.2"}}}}
        self.assertEqual(self.address(container), "172.17.0.2")

    def test_an_address_listed_beside_the_networks_is_taken_where_an_engine_still_lists_one(self):
        container = {
            "NetworkSettings": {"IPAddress": "172.17.0.3", "Networks": {"bridge": {"IPAddress": ""}}}
        }
        self.assertEqual(self.address(container), "172.17.0.3")

    def test_a_container_on_no_network_has_no_address(self):
        for settings in ({}, {"Networks": None}, {"IPAddress": "", "Networks": {"none": {"IPAddress": ""}}}):
            with self.subTest(settings=settings):
                self.assertEqual(self.address({"NetworkSettings": settings}), "")


class Base(unittest.TestCase):
    """The pin is told what the image is built on, as its Dockerfile says."""

    def test_the_dockerfile_s_base_reaches_the_pin(self):
        import yaml

        jobs = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]
        base = next(step for step in jobs["settle"]["steps"] if step.get("id") == "base")
        self.assertIn('first_pin.py" base', base["run"])
        self.assertIn('--directory "${DIRECTORY%/}"', base["run"])
        self.assertEqual(jobs["settle"]["outputs"]["base"], "${{ steps.base.outputs.base }}")
        self.assertEqual(jobs["pin"]["with"]["built_on"], "${{ needs.settle.outputs.base }}")


class Pinned(unittest.TestCase):
    """An image another plugin runs is proved and pinned against that plugin's manifest."""

    def test_its_manifest_is_that_plugins_and_the_pin_is_moved_there(self):
        import yaml

        jobs = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]
        for job in ("settle", "posture"):
            with self.subTest(job=job):
                checkout = next(
                    step
                    for step in jobs[job]["steps"]
                    if step.get("name") == "The plugin that runs the image, where it is built apart from it"
                )
                self.assertEqual(checkout["if"], "inputs.pinned_in != ''")
                self.assertEqual(
                    checkout["with"]["repository"], "${{ inputs.pinned_in }}"
                )
                self.assertEqual(checkout["with"]["ref"], "main")
        self.assertEqual(jobs["pin"]["with"]["repository"], "${{ inputs.pinned_in }}")
        self.assertEqual(
            jobs["pin"]["with"]["directory"], "${{ inputs.pinned_in != '' && '.' || inputs.directory }}"
        )


class ThePublishedImage(workflow_steps.Scratch):
    """The image posture runs is the published one, pulled at the digest the publish job
    made, and asked for again where the registry puts it off."""

    def test_it_is_pulled_at_its_digest_and_tagged_for_the_run(self):
        (self.root / "bin").mkdir()
        docker = self.root / "bin" / "docker"
        docker.write_text('#!/bin/sh\necho "$*" >> "$(dirname "$0")/asked"\n')
        docker.chmod(0o755)
        env = {
            "PATH": f"{self.root / 'bin'}:{os.environ['PATH']}",
            "TOOLING": str(TOOLING),
            "MODE": "publish",
            "IMAGE": IMAGE,
            "DIGEST": DIGEST,
            "DIRECTORY": ".",
        }
        subprocess.run(
            ["bash", "-c", step("posture", "The image to run, built here or as published")],
            cwd=self.root,
            env=env,
            check=True,
            capture_output=True,
        )
        self.assertEqual(
            (self.root / "bin" / "asked").read_text().splitlines(),
            [f"pull --quiet {IMAGE}@{DIGEST}", f"tag {IMAGE}@{DIGEST} first-party-image:candidate"],
        )


if __name__ == "__main__":
    unittest.main()
