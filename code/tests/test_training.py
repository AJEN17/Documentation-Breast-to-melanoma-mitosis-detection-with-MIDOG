import json
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


@unittest.skipUnless(all(find_spec(name) for name in ("torch", "torchvision", "PIL")), "detector extras required")
class PortableTrainingTests(unittest.TestCase):
    def test_source_fit_and_matched_continuations(self):
        import torch

        from make_training_example import make_example
        from midog_ce import training

        torch.set_num_threads(2)
        with TemporaryDirectory() as folder:
            root = Path(folder) / "invented"
            make_example(root)
            presets = dict(training.RECIPES, auxiliary=training.Recipe(12600, 5670, 1),
                           adapt=training.Recipe(500, 500, 1, 1))
            with patch.object(training, "RECIPES", presets):
                fit = training.train(root / "source.json", root / "source-fit", recipe="auxiliary", updates=1, device="cpu")
                self.assertEqual((fit["updates"], fit["schedule_updates"]), (1, 12600))
                state = torch.load(root / "source-fit/last.pt", weights_only=True)
                self.assertEqual(state["completed"], 1)
                self.assertTrue(state["optimizer"]["state"])
                self.assertFalse((root / "source-fit/best.pt").exists())

                spec = json.loads((root / "adapt.json").read_text())
                target = spec.pop("target")
                (root / "a.json").write_text(json.dumps(spec))
                training.train(root / "a.json", root / "a-fit", recipe="adapt", arm="A", updates=1, device="cpu")
                training.train(root / "adapt.json", root / "ce-fit", recipe="adapt", arm="CE", updates=1, device="cpu")
                control = json.loads((root / "a-fit/updates.jsonl").read_text())
                ce = json.loads((root / "ce-fit/updates.jsonl").read_text())
                self.assertEqual(control["source_fingerprints"], ce["source_fingerprints"])
                self.assertEqual(control["source_loss"], ce["source_loss"])
                self.assertIsNone(control["target_loss"])
                self.assertTrue(ce["target_loss"])
                self.assertTrue(ce["target_schedule_sha256"])
                adapted = torch.load(root / "ce-fit/last.pt", weights_only=True)
                self.assertEqual((adapted["arm"], adapted["completed"], adapted["schedule_updates"]), ("CE", 1, 500))
                for key, value in state["model"].items():
                    if key.endswith(("running_mean", "running_var", "num_batches_tracked")):
                        self.assertTrue(torch.equal(value, adapted["model"][key]), key)

                with self.assertRaisesRegex(ValueError, "only that arm's training inputs"):
                    training.train(root / "adapt.json", root / "bad", recipe="adapt", arm="A", updates=1, device="cpu")
                target[0]["cells"][0]["review_complete"] = False
                spec["target"] = target
                (root / "bad.json").write_text(json.dumps(spec))
                with self.assertRaisesRegex(ValueError, "only reviewed"):
                    training.train(root / "bad.json", root / "bad", recipe="adapt", arm="CE", updates=1, device="cpu")
                self.assertFalse((root / "bad").exists())


if __name__ == "__main__":
    unittest.main()
