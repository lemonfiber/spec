"""What a built part's Dockerfile stands in for, and that a revision still running what
its Dockerfile builds on ships nothing — ARCH-R285."""

from __future__ import annotations

import contextlib
import io
import os
import pathlib
import shutil
import tempfile
import unittest

import first_pin

DIGEST = "sha256:" + "3a" * 32
OTHER = "sha256:" + "3b" * 32
DOCKERFILE = f"FROM caddy:2.11.6@{DIGEST}\nUSER 1000:1000\n"
#: The image `lemonfiber/lemonfiber-door` builds.
DOOR = "ghcr.io/lemonfiber/door"


def manifest(image: str, digest: str = DIGEST, **service: object) -> dict:
    return {
        "plugin": {"id": "door"},
        "service": [{"id": "door", "image": image, "digest": digest, **service}],
    }


class BuiltOn(unittest.TestCase):
    def test_the_last_from_is_read_with_its_flags_tag_and_stage_aside(self):
        for dockerfile, base in (
            (DOCKERFILE, ("caddy", DIGEST)),
            (f"from --platform=$BUILDPLATFORM caddy@{DIGEST} AS door\n", ("caddy", DIGEST)),
            (
                f"FROM rust@{OTHER} AS build\nFROM localhost:5000/x/y:1@{DIGEST}\n",
                ("localhost:5000/x/y", DIGEST),
            ),
            ("FROM caddy:2.11.6\n", ("caddy", None)),
            ("RUN true\n", None),
            ("FROM\n", None),
        ):
            with self.subTest(dockerfile=dockerfile):
                self.assertEqual(first_pin.built_on(dockerfile), base)

    def test_the_base_is_the_last_from_s_image_and_tag(self):
        for dockerfile, base in (
            (DOCKERFILE, "caddy:2.11.6"),
            (f"FROM rust@{OTHER} AS build\nFROM localhost:5000/x/y:1@{DIGEST}\n", "localhost:5000/x/y:1"),
            (f"FROM caddy@{DIGEST}\n", ""),
            ("RUN true\n", ""),
            (None, ""),
        ):
            with self.subTest(dockerfile=dockerfile):
                self.assertEqual(first_pin.base_of(dockerfile), base)


class Ships(unittest.TestCase):
    def test_a_part_still_running_what_its_dockerfile_builds_on_ships_nothing_at_any_digest(self):
        for digest in (DIGEST, OTHER):
            with self.subTest(digest=digest):
                why = first_pin.unshipped(manifest("caddy", digest), DOCKERFILE, DOOR)
                self.assertIsNotNone(why)
                self.assertIn("ghcr.io/lemonfiber/door", why or "")

    def test_a_part_running_its_own_image_another_image_or_no_dockerfile_ships(self):
        for pinned, dockerfile in (
            (manifest("ghcr.io/lemonfiber/door"), DOCKERFILE),
            (manifest("ghcr.io/gethomepage/homepage"), f"FROM gcr.io/distroless/static@{DIGEST}\n"),
            (manifest("caddy"), None),
            ({"plugin": {"id": "door"}, "service": [{"id": "door-adapter", "image": "caddy"}]}, DOCKERFILE),
        ):
            with self.subTest(pinned=pinned, dockerfile=dockerfile):
                self.assertIsNone(first_pin.unshipped(pinned, dockerfile, DOOR))


#: The caddy plugin: Caddy rebuilt by `lemonfiber-caddy`, and the plugin's own adapter in
#: front of it, both named `caddy` under two organisations.
FRONTING = {
    "plugin": {"id": "caddy"},
    "service": [
        {"id": "caddy", "image": "ghcr.io/lemonfiber/caddy"},
        {"id": "caddy-adapter", "image": "ghcr.io/lemonfiber-plugins/caddy", "fronts": "caddy"},
    ],
}


class TwoOrganisations(unittest.TestCase):
    def test_a_rebuilt_upstream_and_the_plugins_adapter_of_one_id_are_read_apart(self):
        rebuilt = f"FROM caddy:2.11.9@{DIGEST}\n"
        adapter = f"FROM gcr.io/distroless/static@{OTHER}\n"
        self.assertIsNone(first_pin.unshipped(FRONTING, rebuilt, "ghcr.io/lemonfiber/caddy"))
        self.assertIsNone(first_pin.unshipped(FRONTING, adapter, "ghcr.io/lemonfiber-plugins/caddy"))
        self.assertEqual(first_pin.stands_in(FRONTING, adapter, "ghcr.io/lemonfiber-plugins/caddy"), "adapter")

    def test_a_built_part_runs_the_image_its_own_repository_builds(self):
        part = manifest("ghcr.io/lemonfiber-plugins/door")
        self.assertEqual(first_pin.stands_in(part, "FROM scratch\n", "ghcr.io/lemonfiber-plugins/door"), "built")
        self.assertEqual(first_pin.stands_in(part, "FROM scratch\n", DOOR), "")
        self.assertEqual(first_pin.stands_in(manifest(DOOR), "FROM scratch\n", "ghcr.io/lemonfiber-plugins/door"), "")


class StandsIn(unittest.TestCase):
    def test_what_the_built_image_stands_in_for(self):
        for pinned, dockerfile, said in (
            (FRONTING, "FROM scratch\n", "adapter"),
            (manifest("ghcr.io/lemonfiber/door"), "FROM scratch\n", "built"),
            (manifest("caddy"), DOCKERFILE, "built unpinned"),
            (manifest("caddy", OTHER), DOCKERFILE, ""),
            (manifest("caddy"), "FROM caddy:2.11.6\n", ""),
            (manifest("caddy", speaks=["stream.guard@1"]), DOCKERFILE, ""),
            (manifest("ghcr.io/lemonfiber/door", speaks=["stream.guard@1"]), DOCKERFILE, "adapter"),
            (manifest("caddy"), None, ""),
        ):
            with self.subTest(pinned=pinned, dockerfile=dockerfile):
                self.assertEqual(first_pin.stands_in(pinned, dockerfile, DOOR), said)


class Pinned(unittest.TestCase):
    """Which images the live pass still takes from their pin."""

    GATE = "ghcr.io/lemonfiber/gate"

    def pins(self, dockerfile: str | None, own: str, *services: dict) -> list[str]:
        named = [{"digest": DIGEST, **one} for one in services]
        return first_pin.pinned({"plugin": {"id": "gate"}, "service": named}, dockerfile, own)

    def test_a_service_that_speaks_from_another_image_keeps_its_pin_beside_the_one_built(self):
        ours = {"id": "gate", "image": self.GATE, "speaks": ["request.gate@1"]}
        other = {"id": "watch", "image": "ghcr.io/lemonfiber/watch", "speaks": ["status.watch@1"]}
        adapter = {"id": "gate-adapter", "image": "ghcr.io/lemonfiber-plugins/gate", "fronts": "gate"}
        watch = f"ghcr.io/lemonfiber/watch@{DIGEST}"
        self.assertEqual(self.pins("FROM scratch\n", self.GATE, ours, other), [watch])
        self.assertEqual(self.pins("FROM scratch\n", adapter["image"], adapter, other), [watch])

    def test_a_second_service_of_the_built_image_that_speaks_nothing_keeps_its_pin(self):
        ours = {"id": "gate", "image": self.GATE, "speaks": ["request.gate@1"]}
        egress = {"id": "gate-egress", "image": self.GATE}
        self.assertEqual(self.pins("FROM scratch\n", self.GATE, ours, egress), [f"{self.GATE}@{DIGEST}"])

    def test_a_built_part_is_taken_from_no_pin_and_a_tree_that_builds_nothing_from_every_one(self):
        ours = {"id": "gate", "image": self.GATE}
        self.assertEqual(self.pins("FROM scratch\n", self.GATE, ours), [])
        self.assertEqual(self.pins(None, self.GATE, ours), [f"{self.GATE}@{DIGEST}"])


class Command(unittest.TestCase):
    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.root, True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.root)

    def ran(
        self, *asked: str, directory: str | None = None, repository: str = "LemonFiber/lemonfiber-door"
    ) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        given = str(self.root) if directory is None else directory
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = first_pin.main([*asked, "--repository", repository, "--directory", given])
        return code, out.getvalue(), err.getvalue()

    def test_a_directory_or_file_leading_out_of_the_working_directory_is_refused(self):
        outside = pathlib.Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, outside, True)
        (outside / "plugin.toml").write_text('[plugin]\nid = "door"\n', encoding="utf-8")
        (outside / "Dockerfile").write_text(DOCKERFILE, encoding="utf-8")
        self.assertEqual(self.ran("ships", directory=str(outside))[0], 2)
        self.assertEqual(self.ran("ships", directory="..")[0], 2)
        for name in ("plugin.toml", "Dockerfile"):
            with self.subTest(name):
                for held in ("plugin.toml", "Dockerfile"):
                    (self.root / held).unlink(missing_ok=True)
                (self.root / "plugin.toml").write_text('[plugin]\nid = "door"\n', encoding="utf-8")
                (self.root / name).unlink(missing_ok=True)
                (self.root / name).symlink_to(outside / name)
                code, _, said = self.ran("ships")
                self.assertEqual(code, 2)
                self.assertIn("leads out of the working directory", said)

    def test_a_revision_before_its_first_pin_is_refused_by_name_and_stands_in_unpinned(self):
        (self.root / "plugin.toml").write_text(
            f'[plugin]\nid = "door"\n\n[[service]]\nid = "door"\nimage = "caddy"\ndigest = "{DIGEST}"\n',
            encoding="utf-8",
        )
        (self.root / "Dockerfile").write_text(DOCKERFILE, encoding="utf-8")
        code, _, said = self.ran("ships")
        self.assertEqual(code, 1)
        self.assertIn("ships nothing", said)
        self.assertEqual(self.ran("stands-in"), (0, "built unpinned\n", ""))

    def test_a_revision_running_its_own_image_ships(self):
        (self.root / "plugin.toml").write_text(
            '[plugin]\nid = "door"\n\n[[service]]\nid = "door"\nimage = "ghcr.io/lemonfiber/door"\n',
            encoding="utf-8",
        )
        (self.root / "Dockerfile").write_text(DOCKERFILE, encoding="utf-8")
        self.assertEqual(self.ran("ships"), (0, "", ""))

    def test_pinned_prints_each_pin_the_built_image_does_not_stand_in_for(self):
        (self.root / "plugin.toml").write_text(
            '[plugin]\nid = "door"\n\n[[service]]\nid = "door"\nimage = "ghcr.io/lemonfiber/door"\n'
            'digest = "sha256:aa"\nspeaks = ["invite.decline@1"]\n\n[[service]]\nid = "door-store"\n'
            'image = "docker.io/library/postgres"\ndigest = "sha256:bb"\n',
            encoding="utf-8",
        )
        (self.root / "Dockerfile").write_text(DOCKERFILE, encoding="utf-8")
        self.assertEqual(self.ran("pinned"), (0, "docker.io/library/postgres@sha256:bb\n", ""))

    def test_a_repository_building_no_image_is_a_usage_failure(self):
        (self.root / "plugin.toml").write_text('[plugin]\nid = "door"\n', encoding="utf-8")
        (self.root / "Dockerfile").write_text(DOCKERFILE, encoding="utf-8")
        code, _, said = self.ran("ships", repository="lemonfiber/spec")
        self.assertEqual(code, 2)
        self.assertIn("REPO-R112", said)

    def test_base_reads_the_dockerfile_alone(self):
        self.assertEqual(self.ran("base"), (0, "base=\n", ""))
        (self.root / "Dockerfile").write_text(DOCKERFILE, encoding="utf-8")
        self.assertEqual(self.ran("base"), (0, "base=caddy:2.11.6\n", ""))

    def test_a_manifest_that_cannot_be_read_is_a_usage_failure(self):
        code, _, said = self.ran("ships")
        self.assertEqual(code, 2)
        self.assertIn("plugin.toml", said)


if __name__ == "__main__":
    unittest.main()
